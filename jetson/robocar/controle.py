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


FREADA = 0.05      # comando de roda ate isso = PWM <= ~0,22 com a zona morta: o motor nao gira (freio, slow decay)


TRANCO = 9.0   # D-085: valor de _destravar que pede tranco (as duas rodas no maximo por destravar_tranco_s)


def _limitar(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


class Controlador(object):

    def __init__(self, cfg_controle, cfg_parada):
        self.c = cfg_controle
        self.p = cfg_parada
        self.estado = AGUARDANDO
        self.motivo = ""
        self.t_quadro = None
        self.dt_quadro = None     # D-088: intervalo medio entre quadros (nao zera na largada)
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
        self.e_perdeu = 0.0     # D-081: erro de perto quando a linha sumiu (borda = ela saiu por aquele lado)
        self.t_agora = 0.0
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
        self.t_reta_ult = None  # ultimo quadro com reta confirmada (D-091: freio da roda de fora)
        self.vel_cm_s = None    # D-092: velocidade pelo encoder (media curta) e o ultimo instante andando quase reto
        self.d_vel = None       #   (as duas rodas >= 0,2) com ela acima de fora_saida_cm_s
        self.t_vel = None
        self.t_rapido = None
        self.t_cruz = None      # ultimo instante em que viu um cruzamento com a linha continuando acima (D-071)
        self.avanco_cruz = False   # o AVANCANDO atual comecou logo depois de ver esse cruzamento
        self.hist_erros = []    # |erro| e |erro_longe| dos ultimos quadros seguindo (cruzamento x curva)
        self.quadros_linha = 0  # quadros seguidos com a linha confirmada, enquanto perdida
        self.quadros_uma = 0    # D-084: quadros seguidos com a linha do lado certo numa faixa so, girando
        self.e_uma = 0.0
        self.cont_box = 0       # quadros seguidos vendo a entrada do box
        self.hist_box = []      # entrada do box vista nos ultimos quadros (janela)
        self.cont_cancelar = 0  # quadros seguidos vendo a linha no centro depois de "entrar no box"
        self.box_cancelados = 0
        self.cont_cheio = 0     # quadros seguidos vendo o box preenchido (mancha macica)
        self.box_pelo_cheio = False   # entrou no box pela mancha (box_cheio_cm) e nao pela borda (box_cm)
        self.no_box = False     # entrou no box: segue reto ate parar, sem olhar a linha
        self.dist = None        # distancia andada desde a largada (cm, encoder) ou None
        self.dist_ajuste = 0.0  # D-105: somado ao encoder depois de acertar a posicao na ancora
        self.ancorou = False
        self.busca_mem = False  # D-104: esta busca e num ponto conhecido da pista, para o lado esperado
        self.d_perdeu = None
        self.t_freio = None     # D-080: desde quando a roda de dentro esta em 0 (freio) seguindo a linha
        self.t_freio_ult = None
        self.t_mov = None       # destravar: ultimo instante/distancia em que o encoder andou
        self.d_mov = None
        self.destravar_desistiu = False
        self.hist_img = []      # D-085: (t, erro, erro_longe) recentes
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
        self.dist = None if dist_cm is None else dist_cm + self.dist_ajuste
        self.t_agora = t
        self._medir_quadro(t)
        esq, dir_, info = self._atualizar(det, t)
        self._lembrar_imagem(det, t)
        b = self._destravar(t, esq, dir_)
        if b >= TRANCO:
            esq, dir_ = 1.0, 1.0        # D-085: tranco curto com as duas rodas no maximo (o "tapinha")
        elif b > 0:
            def somar(w):
                return w if w == 0 else (1.0 if w > 0 else -1.0) * min(1.0, abs(w) + b)
            esq, dir_ = somar(esq), somar(dir_)
        info["destravar"] = b
        return esq, dir_, info

    def _medir_quadro(self, t):
        """D-088 (21:13 e 21:19 de 04/12): a Jetson processou a 34-38 fps (19 ms por quadro, buracos de ate 180 ms)
        em vez de 57-60 fps (8 ms); ja no AGUARDANDO. Com o atraso maior a mesma correcao chega tarde: o robo
        ziguezagueou de uma borda a outra da linha (u de +0,45 a -0,45 a cada ~0,3 s) e perdeu a linha. Media
        movel do intervalo entre quadros; um buraco maior que 0,5 s (parado, pausa) nao entra."""
        if self.t_quadro is not None and 0 < t - self.t_quadro < 0.5:
            dt = t - self.t_quadro
            self.dt_quadro = dt if self.dt_quadro is None else 0.9 * self.dt_quadro + 0.1 * dt
        self.t_quadro = t

    def fator_quadro(self):
        """D-088: 1,0 com os quadros no ritmo normal (ate quadro_ref_s); mais devagar, a correcao e a velocidade acima
        de v_min encolhem na proporcao (ate quadro_fator_min). 0 em quadro_ref_s desliga."""
        ref = self.c.get("quadro_ref_s", 0.0)
        if ref <= 0 or not self.dt_quadro:
            return 1.0
        return _limitar(ref / self.dt_quadro, self.c.get("quadro_fator_min", 0.5), 1.0)

    def _destravar(self, t, esq, dir_):
        """29/11: armado e mandando ~50 % de PWM, o robo ficou 8 s parado na largada ate um empurrao (atrito
        da esfera no piso). Se o encoder nao anda por destravar_apos_s com as rodas comandadas, soma forca
        aos poucos (destravar_taxa por s, ate destravar_max) ate ele se mexer. Sem resposta mesmo assim por
        destravar_desiste_s, desiste ate o encoder voltar a contar (encoder solto: nao da para saber se andou;
        30/11 desistir ate a proxima largada deixou o giro de busca travado sem ajuda o resto da volta)."""
        c = self.c
        ativo = (self.dist is not None and c["destravar_max"] > 0 and not self.destravar_desistiu
                 and self.estado in (SEGUINDO, AVANCANDO, BUSCANDO) and max(abs(esq), abs(dir_)) >= 0.05
                 and esq != 0 and dir_ != 0)       # roda em 0 = freada de proposito (pivo da busca): o
                                                   #   encoder dela parado nao e trava
        if self.destravar_desistiu and self.dist is not None and self.dist - self.d_desistiu >= 0.5:
            self.destravar_desistiu = False     # o encoder voltou a contar: vale de novo na proxima trava
        if not ativo or self.d_mov is None or self.dist - self.d_mov >= 0.5:
            self.t_mov, self.d_mov = t, self.dist
            return 0.0
        parado = t - self.t_mov - c["destravar_apos_s"]
        if parado <= 0:
            return 0.0
        # D-085 (18:22, fotos 0007-0023): parado num degrau entre os blocos da pista, mandando virar (E 0,10/D 0,70) com a
        # forca extra no maximo (E 0,60/D 1,00), a imagem ficou parada 4,8 s e o robo so andou com um tapinha. Girando
        # com a imagem parada e trava de verdade (nao encoder solto): nao desiste e da trancos com as duas rodas
        no_max = parado - c["destravar_max"] / c["destravar_taxa"]
        tranco = c.get("destravar_tranco_s", 0.0)
        if tranco > 0 and no_max > 0 and abs(esq - dir_) >= 0.2 and self._imagem_parada(t):
            ciclo = no_max % max(tranco, c.get("destravar_tranco_periodo_s", 0.5))
            return TRANCO if ciclo < tranco else c["destravar_max"]
        if parado > c["destravar_max"] / c["destravar_taxa"] + c["destravar_desiste_s"]:
            self.destravar_desistiu = True
            self.d_desistiu = self.dist
            print("AVISO: forca extra nao fez o encoder andar; desligada ate ele voltar a contar (encoder solto? "
                  "motor sem forca? confira a tensao dos motores)")
            return 0.0
        return min(c["destravar_max"], c["destravar_taxa"] * parado)

    def _lembrar_imagem(self, det, t):
        """D-085: ultimos quadros (t, erro, erro_longe), para saber se a imagem esta parada."""
        janela = self.c.get("destravar_imagem_s", 0.5)
        self.hist_img = [h for h in self.hist_img if t - h[0] <= janela] + [(t, det.get("erro"), det.get("erro_longe"))]

    def _imagem_parada(self, t):
        """A linha nao se mexeu na imagem em destravar_imagem_s (variacao <= destravar_imagem_var em perto e longe).
        Numa reta a imagem tambem fica igual andando: por isso so vale mandando virar (quem chama confere)."""
        h = self.hist_img
        if not h or t - h[0][0] < 0.8 * self.c.get("destravar_imagem_s", 0.5) or any(x[1] is None for x in h):
            return False
        lim = self.c.get("destravar_imagem_var", 0.04)
        for k in (1, 2):
            vals = [x[k] if x[k] is not None else x[1] for x in h]
            if max(vals) - min(vals) > lim:
                return False
        return True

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
                         # D-082: linha deitada nao conta; D-085: nem a borda do box preto (dentro da mancha)
                         and det.get("n_validos", 0) - det.get("n_deitadas", 0) - det.get("n_na_mancha", 0) <= 0
                         and t - self.t_inicio >= self.c["box_tempo_minimo_s"]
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
                       # D-085: dentro do box preto, a borda da etiqueta branca parece linha (fica dentro da mancha)
                       and det.get("n_validos", 0) - det.get("n_na_mancha", 0) >= self.c["box_cancelar_faixas"])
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

        if self._linha_ao_lado(det, t):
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
        # D-084 (17:55, fotos 0034-0037): no U, com a linha de perto ja na borda esquerda (-0,66), a faixa de longe
        # pegou o topo do U (+0,21) e o robo virou para a direita: a linha saiu pela borda e ele achou o outro braco,
        # no sentido contrario. Linha de perto na borda e a de longe do outro lado: vale a de perto (a camera
        # nao pode perder a linha); o peso de longe volta conforme ela vem para o meio
        peso_longe = 1.0
        a, b = c.get("frente_corta_de", 0.0), c.get("frente_corta_ate", 0.0)
        if b > a > 0 and erro * erro_longe < 0 and abs(erro) > a:
            peso_longe = max(0.0, 1.0 - (abs(erro) - a) / (b - a))
        u = _limitar(c["kp"] * erro + c["kd"] * self.de + c["k_frente"] * peso_longe * erro_longe
                     + c["ki"] * self.integral, -1.0, 1.0)
        info["u_p"], info["u_d"] = c["kp"] * erro, c["kd"] * self.de            # D-108: so para o log
        info["u_f"], info["u_i"] = c["k_frente"] * peso_longe * erro_longe, c["ki"] * self.integral
        # reduz a velocidade quando a linha esta deslocada perto OU longe (curva a frente)
        severidade = max(abs(erro), abs(erro_longe), self._longe_previsto(erro_longe, t))
        # D-093: a linha mais longe (acima da ROI) ja fora do meio = curva chegando: so freia (o rumo nao muda)
        if c.get("antecipa_peso", 0.0) > 0 and det.get("antecipa") is not None:
            severidade = max(severidade, c["antecipa_peso"] * abs(det["antecipa"]))
        # D-099 (12:20, fotos 0054-0060): a ~120 cm/s no fim da reta 1330-1430 cm, o grampo para a direita entrou na
        # ROI 0,2 s antes de a linha sair e ele freou em cima dela (a linha sumiu em 1424-1467 cm em todas as voltas de
        # hoje, 0,45-0,67 s de busca). Acima da ROI a linha ja vira antes. Quanto mais rapido, mais alto ele olha: com a
        # velocidade comum acima de antecipa_v_de, vale o maior |desvio| das sub-faixas acima da ROI ate a fracao
        # (v - de) / (ate - de) delas, de perto para longe (so freia: o rumo continua so pela ROI). Opcional: so entre
        # antecipa_v_zona [de, ate] cm desde a largada (encoder)
        vd, va = c.get("antecipa_v_de", 0.0), c.get("antecipa_v_ate", 0.0)
        desvios = det.get("antecipa_perfil")
        zona = c.get("antecipa_v_zona") or []
        na_zona = not zona or (self.dist is not None and zona[0] <= self.dist <= zona[1])
        if va > vd > 0 and desvios and self.v_ant > vd and na_zona:
            k = max(1, min(len(desvios), int(min(1.0, (self.v_ant - vd) / (va - vd)) * len(desvios) + 0.999)))
            info["antecipa_v"] = max(abs(d) for d in desvios[:k])
            severidade = max(severidade, c.get("antecipa_v_peso", 1.0) * info["antecipa_v"])
        # D-070: segura o pico (num S, nao acelera entre uma curva e a outra) e so libera v_reta numa reta confirmada
        decai = c.get("sev_decai", 0.0)
        # D-102 (pista conhecida): na saida de uma curva para uma reta, o pico seguro e a confirmacao da reta atrasavam
        # a aceleracao 0,35-0,87 s; ali a severidade cai mais rapido e a reta confirma mais cedo
        saida = self.dist is not None and any(z[0] <= self.dist <= z[1] for z in c.get("saidas_reta", []))
        if saida:
            info["saida_reta"] = True
            decai = c.get("saida_sev_decai", 0.0) or decai
        if decai > 0 and self.t_sev is not None:
            self.sev_pico = max(severidade, self.sev_pico - decai * max(0.0, t - self.t_sev))
        else:
            self.sev_pico = severidade
        self.t_sev = t
        topo = c["v_max"]
        self.reta = self._reta_confirmada(det, t, severidade,
                                          (c.get("saida_reta_confirma_s", 0.0) or None) if saida else None)
        if self.reta:
            self.t_reta_ult = t
        if self.reta and c.get("v_reta", 0.0) > topo:
            topo = c["v_reta"]
        # D-096 (tomada 1, pista conhecida): de zona_lenta_de a zona_lenta_ate cm desde a largada (encoder), no maximo
        # zona_lenta_v. No U do fim da reta longa (907-973 cm em 12 voltas) a busca acertou 6 de 6 ate ~83 cm/s e errou 6
        # de 7 acima de ~89: so ali o robo chega devagar, e o resto da volta fica como a de 35,0 s
        v_min, sev_max = c["v_min"], c["severidade_max"]
        # D-097 (tomada 1, pista conhecida): nos trechos de curvas onde a linha nunca sumiu nas voltas boas, curva mais
        # rapida: v_min e severidade_max maiores (na curva no limite nada muda: a roda de fora ja esta em roda_fora_max)
        # Cada zona: [de, ate] (valores zona_rapida_*) ou [de, ate, v_min, severidade_max] (valores dela)
        # D-101 (2o round, pista conhecida): opcionais [.., v_max, roda_fora_max] da zona: velocidade fora da reta e
        # teto da roda de fora (a virada no limite) maiores so nos trechos onde a linha nunca sumiu
        for z in (c.get("zonas_rapidas", []) if self.dist is not None else []):
            if z[0] <= self.dist <= z[1]:
                v_min = max(v_min, z[2] if len(z) > 2 else c.get("zona_rapida_v_min", 0.0))
                sev_max = max(sev_max, z[3] if len(z) > 3 else c.get("zona_rapida_sev_max", 0.0))
                if len(z) > 4:
                    topo = max(topo, z[4])
                if len(z) > 5:
                    info["zona_fora_max"] = z[5]
                info["zona_rapida"] = True
                break
        # D-103 (2o round, pista conhecida): outros trechos lentos [[de, ate, v], ...], como a zona lenta (o grampo
        # depois da reta: a linha sumiu em quase toda volta chegando a ~90-130 cm/s e nao sumiu a ~73)
        zonas = c.get("zonas_lentas", [])
        zv = c.get("zona_lenta_v", 0.0)
        if zv > 0:
            zonas = [[c.get("zona_lenta_de", 0.0), c.get("zona_lenta_ate", 0.0), zv]] + list(zonas)
        info["topo_livre"] = max(topo, v_min)
        for z in (zonas if self.dist is not None else []):
            if z[2] > 0 and z[0] <= self.dist <= z[1]:
                topo = min(topo, max(z[2], v_min))
                info["zona_lenta"] = True
                break
        topo = max(topo, v_min)
        fq = self.fator_quadro()
        info["topo_zona"] = topo
        topo = v_min + (topo - v_min) * fq               # D-088: Jetson lenta, menos velocidade acima de v_min
        v = topo - (topo - v_min) * min(1.0, self.sev_pico / sev_max)
        # so a SUBIDA da velocidade comum e limitada (o chassi v3 empina acima de ~0,47 g); frear e virar nao
        a = c.get("acel_max", 0.0)
        if a > 0 and self.t_v is not None and v > self.v_ant:
            v = min(v, self.v_ant + a * max(0.0, t - self.t_v))
        self.v_ant, self.t_v = v, t
        info["sev"] = self.sev_pico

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
        u *= fq                                            # D-088: e correcao menor (o atraso maior a faz chegar tarde)
        lado = erro if abs(erro) > 0.02 else erro_longe
        # D-098 (05/12 11:54, 1542 cm): readquirida depois da curva da saida da reta, a linha atravessava a imagem
        # (perto +0,14, longe -0,53) e sumiu; a busca foi pela de perto (direita), deu a volta inteira, achou a linha
        # do mesmo jeito e repetiu por 6,5 s. Nas voltas boas a 2a busca ali era para o lado para onde a linha ia
        # (so com a de perto perto do meio: com ela na borda e a de longe do outro lado, a de longe e o outro braco do
        # U, D-084)
        if (c.get("busca_lado_longe") and erro * erro_longe < 0 and abs(erro_longe) > abs(erro)
                and abs(erro) <= c.get("busca_lado_longe_perto", 0.35)):
            lado = erro_longe
        if abs(lado) > 0.02:
            self.ultimo_lado = 1.0 if lado > 0 else -1.0

        esq, dir_ = v + u, v - u   # erro > 0: linha a direita -> roda esquerda mais rapida
        # a roda de dentro nunca da re (28/11: girava no proprio eixo) nem fica em 0 (= freio na ESP32 armada);
        # o que faltar a ela vai para a de FORA, mantendo a diferenca 2u. 29/11: limitar |u| a 0,7 x v deixava
        # o robo sem forca para virar depois de frear para a curva (v_min 0,10 -> u <= 0,07) e ele saia da linha
        dentro = min(esq, dir_)
        dentro_min = c["roda_dentro_min"]
        # D-094 (05/12, tudo ou nada): roda_dentro_min < 0 = a de dentro da re e a curva fecha mais. A esquerda nao
        # da re (D-066): com re_so_direita, numa curva para a esquerda (de dentro = esquerda) o minimo e 0 (freio)
        if c.get("re_so_direita") and esq < dir_:
            dentro_min = max(0.0, dentro_min)
        if dentro < dentro_min:
            extra = dentro_min - dentro
            esq, dir_ = esq + extra, dir_ + extra
        esq, dir_ = self._limitar_freio(t, esq, dir_)
        # 05/12 (pista oficial): o que faltava a roda de dentro ia para a de fora, que chegava a 0,86 nas curvas
        # fechadas contra 0,49 na reta: "acelera na curva e desacelera na reta". A de fora nunca passa disso
        # na reta confirmada a correcao e pequena e precisa de espaco acima de v_reta para os dois lados (D-072)
        fora_max = 1.0 if self.reta else info.get("zona_fora_max", c.get("roda_fora_max", 1.0))
        # D-091 (05/12 cedo): no fim da reta longa (~90-100 cm/s) a curva fechada aparece ~0,1 s antes de a linha
        # sair pela borda. Virando forte (roda de dentro freada) com a de fora a 0,7-0,8 o robo nao perde o embalo,
        # passa da curva e a busca gira ~60 cm e pode pegar outro trecho. Logo depois de uma reta, nessa virada, a de
        # fora fica em fora_saida_reta_max: as duas rodas abaixo da velocidade real freiam o robo
        saida = c.get("fora_saida_reta_s", 0.0)
        rapido = self._andando_rapido(t, esq, dir_)
        if (saida > 0 and not self.reta and min(esq, dir_) <= FREADA
                and ((self.t_reta_ult is not None and t - self.t_reta_ult <= saida)
                     or (rapido is not None and t - rapido <= saida))):
            fora_max = min(fora_max, c.get("fora_saida_reta_max", fora_max))
        # D-100 (12:49): na volta de 32,8 s o robo passou 12,3 dos 30,6 s seguindo na virada no limite (de fora no teto
        # 0,8, de dentro em 0). Para a volta mais rapida o teto sobe no resto da volta; no trecho lento do U a de fora
        # fica em zona_lenta_fora_max, como nas voltas em que a busca do U acertou
        zf = c.get("zona_lenta_fora_max", 0.0)
        if zf > 0 and info.get("zona_lenta"):
            fora_max = min(fora_max, zf)
        if esq > fora_max:
            esq = fora_max
        if dir_ > fora_max:
            dir_ = fora_max
        m = max(abs(esq), abs(dir_))
        if m > 1.0:
            esq, dir_ = esq / m, dir_ / m
        info["v"], info["u"], info["fator_quadro"] = v, u, fq
        return esq, dir_, info

    def _andando_rapido(self, t, esq, dir_):
        """D-092 (07:54 de 05/12): a curva fechada do fim da reta longa veio depois de uma curvinha para a esquerda, sem
        reta confirmada, e o freio da D-091 nao agiu (79 cm/s, perdeu a linha). Velocidade pelo encoder (media de
        ~0,1 s); devolve o ultimo instante em que o robo andava quase reto (as duas rodas >= 0,2) acima de
        fora_saida_cm_s, ou None. 0 = desligado."""
        lim = self.c.get("fora_saida_cm_s", 0.0)
        if lim <= 0 or self.dist is None:
            return None
        if self.d_vel is not None and t > self.t_vel:
            v = (self.dist - self.d_vel) / (t - self.t_vel)
            self.vel_cm_s = v if self.vel_cm_s is None else 0.85 * self.vel_cm_s + 0.15 * v
        self.d_vel, self.t_vel = self.dist, t
        if self.vel_cm_s is not None and self.vel_cm_s >= lim and min(esq, dir_) >= 0.2:
            self.t_rapido = t
        return self.t_rapido

    def _limitar_freio(self, t, esq, dir_):
        """D-080 (16:05 de 04/12): roda de dentro em 0 = freio na ESP32 (slow decay). Na entrada da curva vinda da reta
        ele e util (64 -> 19 cm/s em 0,8 s; as freadas normais duram 0,15-0,27 s), mas mantido o robo nao gira em volta
        da roda freada: 15,6 s parado com E 0,00 / D 0,67 (imagem parada) e 3,1 s com a roda de fora patinando. Depois
        de freio_dentro_max_s, a roda de dentro anda a roda_dentro_apos_freio (e o destravar volta a valer: as duas
        rodas comandadas)."""
        lim = self.c.get("freio_dentro_max_s", 0.0)
        if lim <= 0:
            return esq, dir_
        if self.t_freio_ult is None or t - self.t_freio_ult > 0.15:    # voltou a seguir: conta de novo
            self.t_freio = None
        self.t_freio_ult = t
        # 17:39: a roda de dentro oscilava 0,000-0,012 (PWM ~0,19, abaixo da zona morta = freio do mesmo jeito) e cada
        # valor > 0 zerava a conta: 1,2 s travado com a imagem parada. "Freada" = ate FREADA
        if min(esq, dir_) > FREADA or max(esq, dir_) <= 0:
            self.t_freio = None
            return esq, dir_
        if self.t_freio is None:
            self.t_freio = t
        if t - self.t_freio <= lim:
            return esq, dir_
        extra = max(0.0, self.c.get("roda_dentro_apos_freio", 0.0) - min(esq, dir_))
        return esq + extra, dir_ + extra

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

    def _reta_confirmada(self, det, t, severidade, janela=None):
        """D-070: reta = a linha chega ate as faixas de longe (>= reta_faixas) e ficou perto do meio (severidade ate
        reta_sev) durante os ultimos reta_confirma_s (ou janela, D-102). So ai a velocidade pode ir a v_reta."""
        c = self.c
        janela = janela or c.get("reta_confirma_s", 0.0)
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
        self.e_perdeu = 0.0         # viu a linha ao lado indo reto: nao saiu pela borda (D-081 nao vale)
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
            self.quadros_linha = self.quadros_uma = 0
            return erro
        if not self._lado_coerente(det):
            self.quadros_linha = self.quadros_uma = 0
            return None
        if det.get("n_validos", 99) >= self.c.get("readquirir_faixas", 1):
            self.quadros_linha += 1
            self.quadros_uma = 0
        else:
            self.quadros_linha = 0
            # D-084 (17:55, 23,4 s e 48,5 s): girando para a esquerda, a linha ficou parada numa faixa (-0,41 e -0,53)
            # por 0,9 s (giro travado) e nao valia; a busca inverteu e, na 2a vez, pegou uma faixa na borda direita
            # que nao era a pista (fotos 0103-0104) e saiu dela. Vista do lado certo por N quadros seguidos, vale
            # (parada: giro travado; 16:36 alternava +0,45/+0,86 entre dois trechos e nao vale)
            k = self.c.get("readquirir_uma_faixa_quadros", 0)
            if k > 0 and self.estado == BUSCANDO and det.get("n_validos", 0) >= 1:
                parada = self.quadros_uma > 0 and abs(erro - self.e_uma) <= self.c.get("readquirir_uma_faixa_var", 0.05)
                self.quadros_uma = self.quadros_uma + 1 if parada else 1
                self.e_uma = erro
                if self.quadros_uma >= k:
                    self.quadros_uma = 0
                    return erro
            else:
                self.quadros_uma = 0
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
            # D-081 (16:36 e 13:32 de 04/12): a linha saiu pela borda (|erro| >= busca_borda_erro) e, 0,04-0,05 s
            # depois, a busca "achou" uma no meio: o trecho vizinho da serpentina (seguiu 0,2-0,3 s e perdeu). A de
            # verdade volta pela borda do lado do giro (readquiridas boas: |erro| 0,45-1,0 do mesmo lado, 0,17-1,3 s)
            janela = self.c.get("busca_borda_s", 0.0)
            if (janela > 0 and abs(self.e_perdeu) >= self.c.get("busca_borda_erro", 0.6)
                    and self.t_perdeu is not None and self.t_agora - self.t_perdeu <= janela
                    and not self.busca_invertida):
                return e * self.ultimo_lado >= self.c.get("busca_borda_min", 0.3)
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
        self.el_ant = None
        self.d_longe = 0.0
        self.hist_reta = []
        self.reta = False

    def _ancorar(self, info):
        """D-105 (pista conhecida): a linha some no U sempre no mesmo lugar (977-991 cm do encoder nas voltas boas de
        05/12). Na 1a busca com a distancia em [ancora_busca[0], ancora_busca[1]], ela passa a valer ancora_busca[2]:
        o erro do encoder (as buscas somam distancia girando) nao se acumula na segunda metade da volta."""
        a = self.c.get("ancora_busca", [])
        if self.ancorou or len(a) < 3 or self.dist is None or not a[0] <= self.dist <= a[1]:
            return
        delta = a[2] - self.dist
        self.ancorou = True
        self.dist_ajuste += delta
        self.dist = a[2]
        for k in ("d_mov", "d_desistiu", "d_perdeu", "d_vel"):      # distancias guardadas andam junto
            if getattr(self, k, None) is not None:
                setattr(self, k, getattr(self, k) + delta)
        info["ancora"] = delta

    def _busca_memoria(self):
        """D-104: a busca comecou num trecho de buscas_memoria ([de, ate, lado], lado 1 = direita, -1 = esquerda)
        e a imagem mandou girar para o mesmo lado (se discordar, vale a imagem e a busca e a de sempre)."""
        if self.c.get("busca_memoria_v", 0.0) <= 0 or self.dist is None:
            return False
        for z in self.c.get("buscas_memoria", []):
            if z[0] <= self.dist <= z[1]:
                return (z[2] > 0) == (self.ultimo_lado > 0)
        return False

    def _buscar(self, t, info):
        if self.estado != BUSCANDO:
            self.estado = BUSCANDO
            self.e_perdeu = self.ult_erro
            self.t_perdeu = t
            self.t_giro = t
            self.busca_invertida = False
            self._ancorar(info)
            self.busca_mem = self._busca_memoria()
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
        # D-104 (pista conhecida): num ponto onde a linha sempre some, para o lado de sempre, a roda de fora segue
        # na velocidade da virada (busca_memoria_v) em vez de cair para v_busca e subir na rampa
        if self.busca_mem and not self.busca_invertida:
            vb = max(vb, self.c.get("busca_memoria_v", 0.0))
            info["busca_memoria"] = True
        # 05/12 (pista oficial): a roda esquerda nao dava re (encoder parado ate com -0,90) e o giro para a
        # esquerda nao girava. busca_roda_dentro 0: a roda de dentro fica freada e o robo gira em volta dela
        dentro = self.c.get("busca_roda_dentro", -1.0) * vb
        if self.c.get("re_so_direita") and self.ultimo_lado < 0:     # D-094: girando para a esquerda, a de dentro
            dentro = max(0.0, dentro)                                 # e a esquerda (sem re)
        # D-082 (17:39): girando em volta da roda direita freada com a esquerda a 0,75, o encoder andou 0,03 cm em 1,7 s
        # (imagem parada; 16:05 e D-073: tambem para o outro lado). Depois de freio_dentro_max_s, a de dentro anda
        lim = self.c.get("freio_dentro_max_s", 0.0)
        if (lim > 0 and dentro <= FREADA
                and t - (self.t_giro if self.t_giro is not None else self.t_perdeu) > lim):
            dentro = self.c.get("roda_dentro_apos_freio", 0.0)
        return (vb, dentro, info) if self.ultimo_lado > 0 else (dentro, vb, info)
