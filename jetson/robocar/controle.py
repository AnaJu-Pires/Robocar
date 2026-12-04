"""Lei de controle do seguidor de linha (roda na Jetson, na taxa da camera).

Saida: comandos normalizados das rodas esquerda/direita em [-1, 1] (a ESP32 aplica o PWM).

Estados:
  AGUARDANDO -> espera a largada (botao da ESP32) ou inicio manual
  SEGUINDO   -> PD no erro lateral + termo de antecipacao (erro da faixa mais distante)
  AVANCANDO  -> linha sumiu indo reto (ou num cruzamento): segue reto por ate 'avanco_s'; se a linha
                volta, SEGUINDO; se nao volta, PARADO ("fim da linha": e assim que o robo entra no box,
                porque a camera ve o fim da linha antes de as rodas chegarem nele)
  BUSCANDO   -> linha sumiu numa curva: gira para o ultimo lado visto por ate 'tempo_busca_s'
  PARADO     -> fim (fim da linha, linha perdida por muito tempo, marca do box ou comando)
"""

AGUARDANDO = "AGUARDANDO"
SEGUINDO = "SEGUINDO"
BUSCANDO = "BUSCANDO"
AVANCANDO = "AVANCANDO"
PARADO = "PARADO"


class FreioFinal(object):
    """Ao parar: mantem a ESP32 armada com motores em zero (= freio no DRV8833) por 'freio_s' e so
    depois manda desarmar. Desarmada, a ESP32 poe o driver para dormir e a roda fica solta (o robo
    desliza para fora do box)."""

    def __init__(self, freio_s):
        self.freio_s = max(0.0, float(freio_s))
        self.t_desarmar = None

    def parou(self, t):
        """Chamar uma vez, quando o controle entra em PARADO."""
        self.t_desarmar = t + self.freio_s

    def cancelar(self):
        self.t_desarmar = None

    def hora_de_desarmar(self, t):
        """True uma unica vez, quando o tempo de freio acabou."""
        if self.t_desarmar is not None and t >= self.t_desarmar:
            self.t_desarmar = None
            return True
        return False


def compensar_zona_morta(esq, dir_, zona_morta, trim=0.0):
    """Comando de roda w em [-1, 1] -> PWM: 0 continua 0 (freio); |w| > 0 vira zona + (1 - zona) x |w|.

    Medido em 28/11: abaixo de ~0,2 de PWM o motor nao arranca. Sem compensar, toda correcao pequena
    travava a roda de dentro e o robo girava de uma vez (e na largada "se esforcava" para sair).
    Com a compensacao, w pequeno = roda girando devagar, e a direcao fica proporcional.
    trim > 0 da mais forca a roda esquerda (motor esquerdo mais fraco); trim < 0, a direita.
    """
    esq, dir_ = esq * (1.0 + trim), dir_ * (1.0 - trim)
    def um(w):
        if abs(w) < 1e-3 or zona_morta <= 0:
            return 0.0 if abs(w) < 1e-3 else w
        return (1.0 if w > 0 else -1.0) * min(1.0, zona_morta + (1.0 - zona_morta) * abs(w))
    return um(esq), um(dir_)


class Odometro(object):
    """Caminho andado desde a largada (cm) pelos encoders: soma do |movimento| de cada encoder e usa o que
    MAIS contou (29/11: o da roda direita nunca conta e nao pode puxar para baixo). Sempre cresce, inclusive
    girando no lugar (serve para saber se o robo esta se mexendo). None sem telemetria ou sem encoder."""

    def __init__(self, pulsos_por_cm):
        self.ppc = float(pulsos_por_cm)
        self.ant = None
        self.soma = [0, 0]

    def zerar(self, tel):
        if tel:
            self.ant = (tel["enc_e"], tel["enc_d"])
            self.soma = [0, 0]

    def atualizar(self, tel):
        if not tel or self.ppc <= 0 or self.ant is None:
            return None
        atual = (tel["enc_e"], tel["enc_d"])
        for k in (0, 1):
            self.soma[k] += abs(atual[k] - self.ant[k])
        self.ant = atual
        return max(self.soma) / self.ppc


def _limitar(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def _reforcar(esq, dir_, b):
    """Forca extra b (destravar) sem desfazer a curva: a roda mais rapida ganha b e a outra na mesma proporcao
    (em reta = somar b as duas). D-074: somar b as duas tirava a diferenca entre elas e o robo deixava de virar."""
    m = max(abs(esq), abs(dir_))
    if m < 1e-6 or b <= 0:
        return esq, dir_
    k = min(1.0, m + b) / m
    return esq * k, dir_ * k


class Controlador(object):

    def __init__(self, cfg_controle, cfg_parada):
        self.c = cfg_controle
        self.p = cfg_parada
        self.estado = AGUARDANDO
        self.motivo = ""
        self._zerar()

    def _zerar(self):
        self.t_inicio = None
        self.e_ant = None
        self.t_ant = None
        self.de = 0.0
        self.ultimo_lado = 1.0
        self.t_perdeu = None
        self.cont_marca = 0
        self.t_marca = None
        self.v_ant = 0.0     # ultima velocidade comum aplicada (para limitar a subida: acel_max)
        self.t_v = None
        self.integral = 0.0  # soma do erro (compensa motor mais fraco de um lado)
        self.ult_erro = 0.0  # ultimo erro perto/longe vistos (decide AVANCANDO x BUSCANDO)
        self.ult_erro_longe = 0.0
        self.t_busca = None     # ultimo instante em BUSCANDO
        self.t_giro = None      # inicio do giro atual da busca (muda ao inverter o lado)
        self.busca_invertida = False
        self.quadros_lado = 0   # AVANCANDO (sem cruzamentos): quadros seguidos com a linha de um lado
        self.lado_visto = 1.0
        self.ladeou = 0         # quantas vezes trocou AVANCANDO por BUSCANDO assim (log/testes)
        self.hist_tempo = []    # (t, pior |erro|) seguindo, nos ultimos reto_historico_s
        self.hist_reta = []     # (t, severidade) seguindo, nos ultimos reta_confirma_s (libera v_reta)
        self.el_ant = None      # erro_longe e instante do quadro anterior (tendencia: preve a curva)
        self.t_el = None
        self.d_longe = 0.0      # variacao do erro_longe por s (filtrada)
        self.sev_pico = 0.0     # severidade que vale para a velocidade (segura o pico e cai aos poucos)
        self.t_sev = None
        self.reta = False       # reta confirmada no ultimo quadro (log/testes)
        self.hist_v = []        # (t, v comandada) seguindo, ultimos 0,3 s (freio de entrada, D-076)
        self.t_freio = None     # inicio do ultimo freio de entrada
        self.freios = 0
        self.saltos = 0         # saltos de linha ignorados (D-077)
        self.e_trava = None     # D-074: erro de perto de referencia e desde quando nao muda (robo travado na curva)
        self.t_trava = None
        self.trava_visao = 0.0  # forca extra que o "travado pela camera" esta somando agora
        self.t_cruz = None      # ultimo instante em que viu um cruzamento com a linha continuando acima (D-071)
        self.avanco_cruz = False   # o AVANCANDO atual comecou logo depois de ver esse cruzamento
        self.hist_erros = []    # |erro| e |erro_longe| dos ultimos quadros seguindo (cruzamento x curva)
        self.quadros_linha = 0  # quadros seguidos com a linha confirmada, enquanto perdida
        self.cont_box = 0       # quadros seguidos vendo a entrada do box
        self.hist_box = []      # entrada do box vista nos ultimos quadros (janela)
        self.cont_cancelar = 0  # quadros seguidos vendo a linha no centro depois de "entrar no box"
        self.box_cancelados = 0
        self.cont_cheio = 0     # quadros seguidos vendo o box preenchido (mancha macica)
        self.box_pelo_cheio = False   # entrou no box pela mancha (box_cheio_cm) e nao pela borda (box_cm)
        self.no_box = False     # entrou no box: segue reto ate parar, sem olhar a linha
        self.dist = None        # distancia andada desde a largada (cm, encoder) ou None
        self.d_perdeu = None
        self.t_mov = None       # destravar: ultimo instante/distancia em que o encoder andou
        self.d_mov = None
        self.destravar_desistiu = False
        self.d_desistiu = None

    def iniciar(self, t):
        self._zerar()
        self.t_inicio = t
        self.t_v = t
        self.estado = SEGUINDO
        self.motivo = ""

    def aguardar(self):
        self.estado = AGUARDANDO
        self.motivo = ""

    def parar(self, motivo=""):
        self.estado = PARADO
        self.motivo = motivo

    def atualizar(self, det, t, dist_cm=None):
        """Recebe o resultado da visao (e a distancia do encoder, se houver); retorna (esquerda, direita, info)."""
        self.dist = dist_cm
        esq, dir_, info = self._atualizar(det, t)
        b = self._destravar(t, esq, dir_)
        if b > 0:
            esq, dir_ = _reforcar(esq, dir_, b)
        info["destravar"] = max(b, self.trava_visao)
        return esq, dir_, info

    def _destravar(self, t, esq, dir_):
        """29/11: armado e mandando ~50 % de PWM, o robo ficou 8 s parado na largada ate um empurrao (atrito
        da esfera no piso). Se o encoder nao anda por destravar_apos_s com as rodas comandadas, soma forca
        aos poucos (destravar_taxa por s, ate destravar_max) ate ele se mexer. Sem resposta mesmo assim por
        destravar_desiste_s, desiste ate o encoder voltar a contar (encoder solto: nao da para saber se andou;
        30/11 desistir ate a proxima largada deixou o giro de busca travado sem ajuda o resto da volta)."""
        c = self.c
        ativo = (self.dist is not None and c["destravar_max"] > 0 and not self.destravar_desistiu
                 and self.estado in (SEGUINDO, AVANCANDO, BUSCANDO) and max(abs(esq), abs(dir_)) >= 0.05
                 and self._roda_do_encoder(esq, dir_) > c.get("destravar_roda_min", 0.0))
        # roda em 0 = freada de proposito (pivo da busca): o encoder dela parado nao e trava. D-075: idem para a roda
        # de dentro devagar (0,15) numa curva ou na busca: o unico encoder (esquerdo) quase nao anda virando para a
        # esquerda e o destravar levava a roda de fora a 1,0 no meio da curva
        if self.destravar_desistiu and self.dist is not None and self.dist - self.d_desistiu >= 0.5:
            self.destravar_desistiu = False     # o encoder voltou a contar: vale de novo na proxima trava
        if not ativo or self.d_mov is None or self.dist - self.d_mov >= 0.5:
            self.t_mov, self.d_mov = t, self.dist
            return 0.0
        parado = t - self.t_mov - c["destravar_apos_s"]
        if parado <= 0:
            return 0.0
        if parado > c["destravar_max"] / c["destravar_taxa"] + c["destravar_desiste_s"]:
            self.destravar_desistiu = True
            self.d_desistiu = self.dist
            print("AVISO: forca extra nao fez o encoder andar; desligada ate ele voltar a contar (encoder solto? "
                  "motor sem forca? confira a tensao dos motores)")
            return 0.0
        return min(c["destravar_max"], c["destravar_taxa"] * parado)

    def _roda_do_encoder(self, esq, dir_):
        """Comando que o destravar olha: o da roda cujo encoder conta (esp32: so o esquerdo funciona; D-077) ou o
        menor das duas. 16:36: 6,4 s parado com E 0,59 / D 0,18 e o encoder esquerdo parado; com o menor das duas
        (D-075) o destravar nao agiu."""
        enc = self.c.get("destravar_encoder", "ambas")
        if enc == "esquerda":
            return abs(esq)
        if enc == "direita":
            return abs(dir_)
        return min(abs(esq), abs(dir_))

    def _salto_de_linha(self, det, t):
        """D-077 (memoria do lado da curva): 16:36, virando para a direita com a linha na borda (+0,83), no quadro
        seguinte ela 'apareceu' em -0,05 e depois -0,98: era o trecho vizinho da serpentina. O controle virou atras dela
        e a busca foi para o lado errado. A linha de verdade nao atravessa a imagem em um quadro: com o erro anterior
        de um lado (>= salto_lado_min) e o novo do outro, a mais de salto_max, ignora e continua girando para o lado
        em que estava (BUSCANDO), onde a regra de lado coerente ja rejeita a linha do outro lado."""
        c = self.c
        lim = c.get("salto_max", 0.0)
        e = det.get("erro")
        if (lim <= 0 or self.estado != SEGUINDO or e is None or self.e_ant is None or self.t_ant is None
                or t - self.t_ant > 0.15):
            return False
        ant = self.e_ant
        if abs(ant) >= c.get("salto_lado_min", 0.35) and ant * e < 0 and abs(e - ant) >= lim:
            self.ultimo_lado = 1.0 if ant > 0 else -1.0
            self.saltos += 1
            return True
        return False

    def _atualizar(self, det, t):
        info = {"v": 0.0, "u": 0.0}
        if self.estado in (AGUARDANDO, PARADO):
            return 0.0, 0.0, info

        if det.get("cruzamento_continua"):
            self.t_cruz = t
        if self._chegou(det, t):
            self.parar("chegada (marca)")
            return 0.0, 0.0, info

        # entrada do box (29/11): dentro dele o contorno virava "linha" e o robo seguia a borda ate a parede
        if not self.no_box:
            perto = bool(det.get("box") and t - self.t_inicio >= self.c["box_tempo_minimo_s"]
                         and self.estado in (SEGUINDO, AVANCANDO) and self._box_plausivel(det, t))
            # 05/12 (pista oficial: linha continua, sem cruzamentos): chegando pelo grampo, o box preenchido enchia a
            # imagem durante o giro de busca e nao era reconhecido. Mancha macica sem linha fina a vista, seguida
            cheio = bool(det.get("box_cheio")
                         and det.get("n_validos", 0) == 0 and t - self.t_inicio >= self.c["box_tempo_minimo_s"]
                         and self.estado in (SEGUINDO, AVANCANDO, BUSCANDO))
            self.cont_cheio = self.cont_cheio + 1 if cheio else 0
            if self.cont_cheio >= self.c.get("box_cheio_quadros", 1):
                self.no_box = True
                self.box_pelo_cheio = True
                self.cont_cancelar = 0
                self.estado = SEGUINDO      # (re)comeca a contar a distancia a partir daqui
            self.hist_box = (self.hist_box + [perto])[-int(self.c.get("box_janela", 1)):]
            self.cont_box = sum(self.hist_box)
            if not self.no_box and self.cont_box >= self.c["box_quadros"]:
                self.no_box = True
                self.box_pelo_cheio = False
                self.cont_cancelar = 0
                self.estado = SEGUINDO      # (re)comeca a contar a distancia a partir daqui
        if self.no_box:
            # box falso (30/11): depois de "entrar", a linha continuou bem no centro por centenas de quadros.
            # Dentro de um box de verdade a camera so ve as bordas (laterais longe do centro, fundo largo).
            e = det.get("erro")
            central = (e is not None and abs(e) <= self.c["box_cancelar_erro"]
                       and det.get("n_validos", 0) >= self.c["box_cancelar_faixas"])
            self.cont_cancelar = self.cont_cancelar + 1 if central else 0
            if self.cont_cancelar < self.c["box_cancelar_quadros"]:
                esq, dir_, info = self._avancar(t, info)
                b = det.get("box_centro")
                if self.estado == AVANCANDO and b is not None and esq > 0:
                    u = _limitar(self.c["box_kp"] * b, -self.c["box_giro_max"], self.c["box_giro_max"])
                    esq, dir_ = esq + u, dir_ - u
                    info["u"] = u
                return esq, dir_, info
            self.no_box = False
            self.cont_box = 0
            self.hist_box = []
            self.box_cancelados += 1
            self.estado = SEGUINDO

        if self._linha_ao_lado(det, t) or self._salto_de_linha(det, t):
            return self._buscar(t, info)
        erro = self._linha_confirmada(det)
        if erro is None:
            if self.estado == AVANCANDO or (self.estado == SEGUINDO and self._indo_reto(det, t)):
                return self._avancar(t, info)
            return self._buscar(t, info)

        self.estado = SEGUINDO
        erro_longe = det["erro_longe"] if det["erro_longe"] is not None else erro
        c = self.c
        if self.e_ant is not None and t > self.t_ant:   # quadros seguidos com linha
            dt = t - self.t_ant
            derivada = (erro - self.e_ant) / dt
            self.de = 0.7 * self.de + 0.3 * derivada  # filtro passa-baixa simples
            self.integral = _limitar(self.integral + erro * dt, -c["i_max"], c["i_max"])
        self.e_ant, self.t_ant = erro, t
        u = _limitar(c["kp"] * erro + c["kd"] * self.de + c["k_frente"] * erro_longe + c["ki"] * self.integral,
                     -1.0, 1.0)
        # reduz a velocidade quando a linha esta deslocada perto OU longe (curva a frente)
        severidade = max(abs(erro), abs(erro_longe), self._longe_previsto(erro_longe, t))
        # D-070: segura o pico (num S, nao acelera entre uma curva e a outra) e so libera v_reta numa reta confirmada
        decai = c.get("sev_decai", 0.0)
        if decai > 0 and self.t_sev is not None:
            self.sev_pico = max(severidade, self.sev_pico - decai * max(0.0, t - self.t_sev))
        else:
            self.sev_pico = severidade
        self.t_sev = t
        topo = c["v_max"]
        self.reta = self._reta_confirmada(det, t, severidade)
        if self.reta and c.get("v_reta", 0.0) > topo:
            topo = c["v_reta"]
        v = topo - (topo - c["v_min"]) * min(1.0, self.sev_pico / c["severidade_max"])
        # so a SUBIDA da velocidade comum e limitada (o chassi v3 empina acima de ~0,47 g); frear e virar nao
        a = c.get("acel_max", 0.0)
        if a > 0 and self.t_v is not None and v > self.v_ant:
            v = min(v, self.v_ant + a * max(0.0, t - self.t_v))
        self.v_ant, self.t_v = v, t
        dentro_min = c["roda_dentro_min"] if not self._freio_de_entrada(v, t) else 0.0

        self.ult_erro, self.ult_erro_longe = erro, erro_longe
        self.hist_erros = (self.hist_erros + [max(abs(erro), abs(erro_longe))])[-self.c["reto_historico_quadros"]:]
        janela = c.get("reto_historico_s", 0.0)
        self.hist_tempo = [(tt, sev) for tt, sev in self.hist_tempo if t - tt <= janela]
        self.hist_tempo.append((t, max(abs(erro), abs(erro_longe))))
        # D-072 (fisica da curva): numa curva de curvatura k o robo precisa girar a w = v x k, ou seja, a diferenca entre
        # as rodas cresce com a velocidade. O ganho foi ajustado ate v_max; acima disso (reta confirmada, v_reta) a
        # mesma correcao faria uma curva mais aberta: escala u (e o limite) por v / v_max
        escala = max(1.0, v / c["v_max"]) if c.get("giro_pela_velocidade") and c["v_max"] > 0 else 1.0
        u = _limitar(u * escala, -c["giro_max"] * escala, c["giro_max"] * escala)
        lado = erro if abs(erro) > 0.02 else erro_longe
        if abs(lado) > 0.02:
            self.ultimo_lado = 1.0 if lado > 0 else -1.0

        esq, dir_ = v + u, v - u   # erro > 0: linha a direita -> roda esquerda mais rapida
        # a roda de dentro nunca da re (28/11: girava no proprio eixo) nem fica em 0 (= freio na ESP32 armada);
        # o que faltar a ela vai para a de FORA, mantendo a diferenca 2u. 29/11: limitar |u| a 0,7 x v deixava
        # o robo sem forca para virar depois de frear para a curva (v_min 0,10 -> u <= 0,07) e ele saia da linha
        dentro = min(esq, dir_)
        if dentro < dentro_min:
            extra = dentro_min - dentro
            esq, dir_ = esq + extra, dir_ + extra
        # 05/12 (pista oficial): o que faltava a roda de dentro ia para a de fora, que chegava a 0,86 nas curvas
        # fechadas contra 0,49 na reta: "acelera na curva e desacelera na reta". A de fora nunca passa disso
        # na reta confirmada a correcao e pequena e precisa de espaco acima de v_reta para os dois lados (D-072)
        fora_max = 1.0 if self.reta else c.get("roda_fora_max", 1.0)
        if esq > fora_max:
            esq = fora_max
        if dir_ > fora_max:
            dir_ = fora_max
        esq, dir_ = self._travado_pela_camera(erro, esq, dir_, t)
        m = max(abs(esq), abs(dir_))
        if m > 1.0:
            esq, dir_ = esq / m, dir_ / m
        info["v"], info["u"] = v, u
        return esq, dir_, info

    def _freio_de_entrada(self, v, t):
        """D-076: saindo rapido de uma reta para uma curva, a roda de dentro pode ir a 0, que na ESP32 armada e FREIO.
        05/12 16:05 (roda de dentro em 0): saiu da reta a ~78 cm/s e o encoder caiu para ~10 cm/s em 0,3 s; fez o
        grampo. 16:19 (roda de dentro >= 0,15, so menos PWM, sem frear): seguiu a 60-70 cm/s e perdeu a linha nas 4
        saidas de reta. Freada o tempo todo, o robo travava nas curvas lentas (D-074): vale so por freio_entrada_s
        depois de a velocidade comandada cair freio_entrada_queda abaixo do maximo recente (>= freio_entrada_v)."""
        c = self.c
        dur = c.get("freio_entrada_s", 0.0)
        if dur <= 0:
            return False
        self.hist_v = [(tt, vv) for tt, vv in self.hist_v if t - tt <= 0.3] + [(t, v)]
        alto = max(vv for _, vv in self.hist_v)
        if (alto >= c.get("freio_entrada_v", 0.55) and v <= alto - c.get("freio_entrada_queda", 0.15)
                and (self.t_freio is None or t - self.t_freio > dur)):
            self.t_freio = t
            self.freios += 1
            self.hist_v = [(t, v)]       # so volta a disparar depois de acelerar de novo
        return self.t_freio is not None and t - self.t_freio <= dur

    def _travado_pela_camera(self, erro, esq, dir_, t):
        """D-074: 05/12 16:05, numa curva com a roda de dentro em 0 o robo ficou 15 s parado (fotos 0133-0160 iguais,
        erro -0,081 o tempo todo); noutra, a roda esquerda patinava (encoder a 180 cm/s) com a imagem parada. O
        encoder nao serve para isso (so ha o da esquerda, e ele conta patinando). Virando forte (rodas diferentes em
        >= 0,3) e o erro de perto sem mudar mais que trava_visao_tol por trava_visao_s, soma forca as duas rodas aos
        poucos (destravar_taxa por s, ate trava_visao_max) ate a imagem mudar."""
        c = self.c
        tv = c.get("trava_visao_s", 0.0)
        if tv <= 0:
            return esq, dir_
        if (self.e_trava is None or abs(erro - self.e_trava) > c.get("trava_visao_tol", 0.02)
                or abs(esq - dir_) < 0.3):
            self.e_trava, self.t_trava = erro, t
            self.trava_visao = 0.0
            return esq, dir_
        parado = t - self.t_trava - tv
        if parado <= 0:
            return esq, dir_
        self.trava_visao = min(c.get("trava_visao_max", 0.3), c["destravar_taxa"] * parado)
        return _reforcar(esq, dir_, self.trava_visao)

    def _longe_previsto(self, erro_longe, t):
        """D-070 (previsao pelos quadros anteriores): |erro_longe| daqui a prever_s pela tendencia dos ultimos
        quadros. Chegando numa curva, a faixa de longe vai saindo do meio quadro a quadro: freia antes de ela chegar
        longe. So conta quando a linha esta se afastando do meio; 0 sem historico."""
        c = self.c
        if self.el_ant is not None and t > self.t_el:
            d = _limitar((erro_longe - self.el_ant) / (t - self.t_el), -3.0, 3.0)   # pulo de faixa nao vira freada
            self.d_longe = 0.7 * self.d_longe + 0.3 * d
        self.el_ant, self.t_el = erro_longe, t
        prev = erro_longe + self.d_longe * c.get("prever_s", 0.0)
        return min(1.0, abs(prev)) if abs(prev) > abs(erro_longe) else 0.0

    def _reta_confirmada(self, det, t, severidade):
        """D-070: reta = a linha chega ate as faixas de longe (>= reta_faixas) e ficou perto do meio (severidade ate
        reta_sev) durante os ultimos reta_confirma_s. So ai a velocidade pode ir a v_reta."""
        c = self.c
        janela = c.get("reta_confirma_s", 0.0)
        if c.get("v_reta", 0.0) <= 0 or janela <= 0:
            return False
        self.hist_reta = [(tt, sv) for tt, sv in self.hist_reta if t - tt <= janela] + [(t, severidade)]
        cheia = t - self.hist_reta[0][0] >= 0.8 * janela
        return (cheia and det.get("n_validos", 0) >= c.get("reta_faixas", 3)
                and max(sv for _, sv in self.hist_reta) <= c.get("reta_sev", 0.0))

    def _box_plausivel(self, det, t):
        """05/12 (pista oficial): box falso logo depois de achar a linha num grampo, com ela toda a esquerda
        (-0,97). Nas entradas de box de verdade (pista de casa) a linha estava ate 0,35 do centro. So conta
        seguindo a linha a frente (|erro| ate box_erro_max) e nao logo depois de uma busca."""
        if self.t_busca is not None and t - self.t_busca < self.c.get("box_apos_busca_s", 0.0):
            return False
        e = det.get("erro")
        return self.estado != SEGUINDO or e is None or abs(e) <= self.c.get("box_erro_max", 9.0)

    def _linha_ao_lado(self, det, t):
        """Pista sem cruzamentos (cruzamentos false): seguindo reto sem linha (nao no box), a linha aparece de um
        lado, longe do centro -> era curva: passa a girar para esse lado (BUSCANDO), que readquire com as regras
        de sempre. 05/12: ele via a pista a direita por 8 s e seguia reto, porque seguindo reto so vale linha
        perto do centro (os bracos de cruzamento, que essa pista nao tem)."""
        e = det.get("erro")
        if (self.estado != AVANCANDO or self._ignora_lados() or e is None
                or abs(e) <= self.c.get("readquirir_centro", 1.0)):
            self.quadros_lado = 0
            return False
        lado = 1.0 if e > 0 else -1.0
        self.quadros_lado = self.quadros_lado + 1 if lado == getattr(self, "lado_visto", lado) else 1
        self.lado_visto = lado
        if self.quadros_lado < self.c.get("readquirir_quadros", 1):
            return False
        self.quadros_lado = 0
        self.ultimo_lado = lado
        self.estado = BUSCANDO
        self.t_perdeu = t
        self.ladeou += 1
        return True

    def _exige_continuacao(self):
        return self.c.get("cruzamentos", True) and self.c.get("cruzamento_exige_continuacao", False)

    def _cruzamento_recente(self, t):
        return self.t_cruz is not None and t - self.t_cruz <= self.c.get("cruzamento_memoria_s", 0.0)

    def _ignora_lados(self):
        """Seguindo reto sem linha, a linha de um lado e o braco de um cruzamento (ignora) ou a curva (gira)?
        Sem cruzamentos: curva. Com cruzamentos (pista de casa): braco. D-071 (pista oficial: pode ter cruzamentos,
        loops e curvas com a linha deitada): braco so se o AVANCANDO comecou logo depois de ver a linha continuar
        do outro lado de uma faixa larga."""
        if not self.c.get("cruzamentos", True):
            return False
        return self.avanco_cruz or not self._exige_continuacao()

    def _linha_confirmada(self, det):
        """Erro da visao, ou None. Com a linha perdida (BUSCANDO/AVANCANDO), uma deteccao so conta depois
        de aparecer em >= readquirir_faixas faixas por readquirir_quadros quadros seguidos: um pedaco de
        sombra, canto ou rejunte numa faixa so nao faz o robo virar atras dele."""
        erro = det["erro"]
        if erro is None or self.estado not in (BUSCANDO, AVANCANDO):
            self.quadros_linha = 0
            return erro
        if not self._lado_coerente(det):
            self.quadros_linha = 0
            return None
        if det.get("n_validos", 99) >= self.c.get("readquirir_faixas", 1):
            self.quadros_linha += 1
        else:
            self.quadros_linha = 0
        if self.quadros_linha < self.c.get("readquirir_quadros", 1):
            return None
        self.quadros_linha = 0
        return erro

    def _lado_coerente(self, det):
        """03/12: depois de perder a linha o robo pegava OUTRO trecho da pista e cortava caminho.
        Girando para um lado (BUSCANDO), a linha perdida entra pela borda DESSE lado: uma linha que aparece do
        outro lado e longe do centro e outra. Seguindo reto (cruzamento/fim), a continuacao fica a frente: perto
        do centro em alguma faixa."""
        lim = self.c.get("readquirir_centro", 1.0)
        e = det["erro"]
        if self.estado == BUSCANDO:
            return e * self.ultimo_lado >= 0 or abs(e) <= lim
        el = det["erro_longe"] if det["erro_longe"] is not None else e
        return min(abs(e), abs(el)) <= lim

    def _chegou(self, det, t):
        p = self.p
        if not p["usar_marca"] or t - self.t_inicio < p["tempo_minimo_s"]:
            return False
        self.cont_marca = self.cont_marca + 1 if det["marca"] else 0
        if self.t_marca is None and self.cont_marca >= p["frames_confirmacao"]:
            self.t_marca = t
        return self.t_marca is not None and t - self.t_marca >= p["atraso_s"]

    def _indo_reto(self, det, t):
        """A linha sumiu com o robo indo reto (fim da linha / box) ou num cruzamento largo?"""
        lim = self.c["reto_max_erro"]
        if self.c["avanco_s"] <= 0:
            return False
        # D-071: na pista oficial so e cruzamento se a linha continuou acima da faixa larga nos ultimos quadros
        # (12:42 de 05/12: a linha deitada de uma curva tambem e "larga" e mandava seguir reto)
        if (det.get("cruzamento") and self.c.get("cruzamentos", True)    # 29/11: marca "|" antes da curva
                and (self._cruzamento_recente(t) or not self._exige_continuacao())):
            lim_c = self.c["reto_max_erro_cruzamento"]
            # 03/12: no fim da curva fechada a linha ficou deitada (largo = "cruzamento") e so 1 faixa: o ultimo
            # erro era -0,43, mas o longe vinha em -0,7 ha meio segundo. Vale o pior dos ultimos quadros
            # (cruzamentos de verdade em 29/11: <= 0,40; curvas de 03/12: 0,66-0,68)
            return max(self.hist_erros or [0.0]) <= lim_c
        # 05/12 (pista oficial): saindo de uma curva fechada a linha foi sumindo pela lateral; no ultimo quadro
        # so restava a ponta dela em +0,21 (parecia reta), mas meio segundo antes estava em +0,62. Vale o pior
        # dos ultimos quadros, como no cruzamento: curva -> BUSCANDO para o lado dela
        janela = self.c.get("reto_historico_s", 0.0)
        pior = max([sev for tt, sev in self.hist_tempo if t - tt <= janela] or [0.0])
        return abs(self.ult_erro) <= lim and abs(self.ult_erro_longe) <= lim and pior <= lim

    def _avancar(self, t, info):
        c = self.c
        if self.estado != AVANCANDO:
            self.estado = AVANCANDO
            self.t_perdeu = t
            self.d_perdeu = self.dist
            self.avanco_cruz = self._cruzamento_recente(t)
        dt = t - self.t_perdeu
        if self.dist is not None and self.d_perdeu is not None and c["avanco_cm"] > 0 and c["box_cm"] > 0:
            # pelo encoder; o tempo maximo e so seguranca (encoder parado, robo encostado em algo)
            alvo = c["avanco_cm"]
            if self.no_box:
                alvo = c.get("box_cheio_cm", c["box_cm"]) if self.box_pelo_cheio else c["box_cm"]
            fim = self.dist - self.d_perdeu >= alvo or dt > c["avanco_max_s"]
        else:
            fim = dt > c["avanco_s"]
        if fim:
            self.parar("box" if self.no_box else "fim da linha")
            return 0.0, 0.0, info
        self._esquecer_linha()
        # 05/12: entrando logo depois de uma busca, v_ant era ~0,09 (acelerando do zero) e ficava assim: 8 s
        # se arrastando. Nao acelera ao entrar, mas nunca fica abaixo de v_min
        v = min(max(self.v_ant, self.c["v_min"]), self.c["v_avanco"])
        info["v"] = v
        return v, v, info

    def _esquecer_linha(self):
        """Linha perdida: derivadas, tendencia e reta confirmada recomecam do zero quando ela voltar."""
        self.e_ant = None
        self.e_trava = None
        self.trava_visao = 0.0
        self.el_ant = None
        self.d_longe = 0.0
        self.hist_reta = []
        self.reta = False
        self.hist_v = []

    def _buscar(self, t, info):
        if self.estado != BUSCANDO:
            self.estado = BUSCANDO
            self.t_perdeu = t
            self.t_giro = t
            self.busca_invertida = False
        self.t_busca = t
        # D-073: 05/12, as 6 mortes por "linha perdida" das 3 sessoes foram a busca esgotando o tempo, 5 delas girando
        # para a esquerda (em volta da roda esquerda freada, que nao da re e travava o giro). Sem achar a linha em
        # busca_inverter_s, gira uma vez para o outro lado (o giro para a direita anda); a rampa recomeca
        inv = self.c.get("busca_inverter_s", 0.0)
        if inv > 0 and not self.busca_invertida and t - self.t_perdeu > inv:
            self.busca_invertida = True
            self.ultimo_lado = -self.ultimo_lado
            self.t_giro = t
        if t - self.t_perdeu > self.c["tempo_busca_s"]:
            self.parar("linha perdida")
            return 0.0, 0.0, info
        self._esquecer_linha()
        self.v_ant, self.t_v = 0.0, t      # girando no lugar: ao achar a linha, volta a acelerar de 0
        vb = self.c["v_busca"]
        # D-070: 05/12 no grampo, girando em volta da roda esquerda freada com a direita a 0,40, a imagem nao mudou
        # por 1,5 s (fotos 0149-0152): sem forca. Se nao achou a linha em busca_rampa_apos_s, a roda de fora ganha
        # busca_rampa por s ate busca_v_max (a esquerda nao tem encoder para o destravar nesse giro)
        rampa = self.c.get("busca_rampa", 0.0)
        if rampa > 0:
            extra = rampa * max(0.0, t - (self.t_giro if self.t_giro is not None else self.t_perdeu)
                                - self.c.get("busca_rampa_apos_s", 0.0))
            vb = min(max(vb, self.c.get("busca_v_max", vb)), vb + extra)
        # 05/12 (pista oficial): a roda esquerda nao dava re (encoder parado ate com -0,90) e o giro para a
        # esquerda nao girava. busca_roda_dentro 0: a roda de dentro fica freada e o robo gira em volta dela
        # D-075: a fracao e de v_busca (como diz a configuracao), nao da rampa: com a rampa a roda de dentro ia a 0,30
        # e o robo saia em arcos largos e rapidos. Negativo (girar no lugar) acompanha a de fora
        frac = self.c.get("busca_roda_dentro", -1.0)
        dentro = frac * (vb if frac < 0 else self.c["v_busca"])
        return (vb, dentro, info) if self.ultimo_lado > 0 else (dentro, vb, info)
