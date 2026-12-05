"""Deteccao da linha preta por faixas horizontais (logica pura; sem camera e sem janelas).

Algoritmo (detalhes e motivacao em docs/04_software.md e docs/decisoes.md, D-003):
  1. ROI = parte inferior da imagem; limiar (local, adaptativo, fixo ou Otsu) -> mascara de escuro;
     abertura morfologica de abertura_px (some o rejunte do piso, mais fino que a fita).
  2. A ROI e dividida em N faixas, de baixo (perto) para cima (longe).
  3. Em cada faixa: perfil de colunas escuras -> segmentos continuos.
  4. Escolhe o segmento mais proximo da posicao PREVISTA (extrapolada das faixas de baixo
     ou do quadro anterior). Segmento largo demais (cruzamento/marca) ou longe demais da
     previsao (outra linha) nao e usado.
  5. Saida: erro perto, erro longe, inclinacao, flags de cruzamento e de marca.
"""

import cv2
import numpy as np

OK = "ok"
LARGO = "largo"
AUSENTE = "ausente"


def segmentos_1d(perfil, largura_min=2, gap_max=2):
    """Trechos continuos True de um vetor booleano -> lista de (inicio, fim) inclusivos.

    Trechos separados por ate 'gap_max' colunas sao unidos (reflexo/ruido na linha).
    """
    p = np.concatenate(([0], perfil.astype(np.int8), [0]))
    d = np.diff(p)
    inicios = np.flatnonzero(d == 1)
    fins = np.flatnonzero(d == -1) - 1
    segs = []
    for a, b in zip(inicios, fins):
        if segs and a - segs[-1][1] - 1 <= gap_max:
            segs[-1][1] = int(b)
        else:
            segs.append([int(a), int(b)])
    return [(a, b) for a, b in segs if b - a + 1 >= largura_min]


def _centro(seg):
    return 0.5 * (seg[0] + seg[1])


class DetectorLinha(object):

    def __init__(self, cfg_visao, calibracao=None, alinhamento=None):
        self.cfg = cfg_visao
        # camera um pouco torta (03/12): onde a linha aparece em cada faixa com o robo centrado e reto sobre
        # ela (make alinhar). Sem alinhamento, o centro da imagem.
        cf = (alinhamento or {}).get("centro_faixas_frac")
        self.centros_frac = list(cf) if cf and len(cf) == int(cfg_visao["n_faixas"]) else None
        self.n = int(cfg_visao["n_faixas"])
        self.razao = float(cfg_visao["razao_limiar_padrao"])
        self.limiar_fixo = float(cfg_visao["limiar_fixo"])
        if calibracao:
            self.razao = float(calibracao.get("razao") or self.razao)
            self.limiar_fixo = float(calibracao.get("limiar") or self.limiar_fixo)
        self.razao_calibrada = self.razao
        self.razao = min(max(self.razao, float(cfg_visao["razao_min"])), float(cfg_visao["razao_max"]))
        k = max(1, int(cfg_visao.get("abertura_px", 3)))
        self.kernel = np.ones((k, k), np.uint8)
        self.resetar()

    def usar_calibracao(self, branco, preto):
        """Nova calibracao (branco/preto na imagem que a visao usa): mesma conta da calibracao.json."""
        limiar = 0.5 * (branco + preto)
        self.razao_calibrada = limiar / branco
        self.razao = min(max(self.razao_calibrada, float(self.cfg["razao_min"])), float(self.cfg["razao_max"]))
        self.limiar_fixo = limiar
        return self.razao

    def resetar(self):
        self.na_largada = True      # ate achar a linha em 2+ faixas: escolhe pela cadeia mais longa (D-057)
        self.x_ant = [None] * self.n
        self.idade = [0] * self.n   # quadros desde que x_ant de cada faixa foi visto (D-081)
        self.largura_ref = [None] * self.n
        self.frames_sem_linha = 0
        self.limiar_ant = None

    # ------------------------------------------------------------------ limiar
    def mascara_local(self, roi):
        """Modo "local": cada pixel comparado com o chao claro AO REDOR dele (28/11/2026).

        O limiar unico da imagem fazia os cantos (a lente grande-angular escurece as bordas) e as
        sombras virarem "linha": o robo perseguia o canto escuro e girava. Aqui o "branco" de cada
        ponto e a mediana numa janela maior que a largura da linha (a linha some, o chao fica); escuro
        e o que fica abaixo de razao x esse branco. Areas escuras maiores que a janela (sombra,
        canto) tem o proprio "branco" escuro e nao viram linha. Devolve (mascara, limiar tipico).
        """
        # "chao ao redor" = mediana numa janela de ~fundo_px (a linha ocupa menos da metade dela e some);
        # feita numa copia reduzida 4x para custar < 1 ms na Jetson
        h, w = roi.shape[:2]
        peq = cv2.resize(roi, (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA)
        k = max(3, (int(self.cfg["fundo_px"]) // 4) | 1)
        fundo_peq = cv2.medianBlur(peq, k)
        fundo = cv2.resize(fundo_peq, (w, h), interpolation=cv2.INTER_LINEAR)
        razao = min(self.razao, float(self.cfg["razao_local_max"]))
        lim = fundo.astype(np.float32) * razao
        escuro = (roi.astype(np.float32) < lim) & (fundo >= self.cfg["fundo_min"])
        return escuro.astype(np.uint8) * 255, float(np.median(lim[::4, ::4]))

    def calcular_limiar(self, roi):
        modo = self.cfg["limiar_modo"]
        if modo == "fixo":
            return self.limiar_fixo
        amostra = roi[::4, ::4]
        if modo == "otsu":
            t, _ = cv2.threshold(amostra, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            return float(t)
        # adaptativo: a ROI e majoritariamente fundo claro; o percentil alto mede o "branco"
        # atual e o limiar acompanha mudancas de iluminacao e da exposicao automatica.
        branco = float(np.percentile(amostra, self.cfg["percentil_branco"]))
        return float(min(max(branco * self.razao, self.cfg["limiar_min"]), self.cfg["limiar_max"]))

    # ---------------------------------------------------------------- previsao
    @staticmethod
    def _prever_espacial(i, validos):
        if len(validos) >= 2:
            (i0, x0), (i1, x1) = validos[-2], validos[-1]
            return x1 + (x1 - x0) * float(i - i1) / float(i1 - i0)
        return validos[0][1]

    def _prever(self, i, validos, largura):
        # 03/12: a posicao desta faixa no quadro anterior vem primeiro (a 60 fps a linha anda poucos pixels). A
        # extrapolacao das faixas de baixo, entortada pelo X, levava a faixa de cima para o braco do X.
        if self.cfg.get("prever_pelo_quadro_anterior", True) and self.x_ant[i] is not None:
            return self.x_ant[i]
        if len(validos) >= 2:
            (i0, x0), (i1, x1) = validos[-2], validos[-1]
            return x1 + (x1 - x0) * float(i - i1) / float(i1 - i0)
        if len(validos) == 1:
            return validos[0][1]
        if self.x_ant[i] is not None:
            return self.x_ant[i]
        # 03/12: a faixa sem historico proprio aceitava qualquer coisa e o robo pulou da linha (borda direita)
        # para outro trecho da pista a esquerda. Usa a posicao da faixa mais perto que tinha a linha.
        perto = [(abs(j - i), x) for j, x in enumerate(self.x_ant) if x is not None]
        if perto:
            return min(perto)[1]
        return largura / 2.0

    def _segmentos_faixa(self, mascara, i, h_roi, hf, min_pix, cfg, W):
        """Trechos escuros candidatos da faixa i (0 = a de baixo)."""
        yb = h_roi - i * hf
        ya = max(0, yb - hf)
        perfil = np.count_nonzero(mascara[ya:yb], axis=0) >= min_pix
        segs = segmentos_1d(perfil, cfg["largura_min_px"], cfg["gap_max_px"])
        # rejunte, risco, borda de sombra (29/11/2026): espessura media (pixels escuros por linha da faixa) bem
        # menor que a da fita = nao e candidato. Pela media, um risco fino e inclinado tambem sai.
        piso = cfg["largura_ref_min_frac"] * W
        larg_tipica = min(max(self.largura_ref[i] or 0.0, piso), 2.0 * piso)  # linha na diagonal e mais larga
        esp_min = cfg["largura_min_rel"] * larg_tipica
        faixa = mascara[ya:yb]
        return [s for s in segs if np.count_nonzero(faixa[:, s[0]:s[1] + 1]) >= esp_min * (yb - ya)]

    @staticmethod
    def _cadeia_mais_longa(todos, salto_max, W):
        """Sem historico (largada; depois de perder a linha seguindo em frente): a linha e o trecho que mais SOBE pela imagem, faixa a faixa (04/12: largando
        logo antes de um cruzamento, a faixa de baixo so via dois pedacos da fita atravessada, curvada pela lente,
        e o robo seguia um deles). Retorna (faixa inicial, x inicial) da cadeia mais longa que comeca na faixa 0
        ou 1; empate: a que comeca mais embaixo e mais perto do meio. None sem trechos."""
        melhor = None
        for i0 in range(min(2, len(todos))):
            for s0 in todos[i0]:
                x, n = _centro(s0), 1
                for i in range(i0 + 1, len(todos)):
                    perto = [t for t in todos[i] if abs(_centro(t) - x) <= salto_max]
                    if not perto:
                        break
                    x = _centro(min(perto, key=lambda t: abs(_centro(t) - x)))
                    n += 1
                chave = (i0 + n, -i0, -abs(_centro(s0) - W / 2.0))   # alcance (ate onde sobe), depois mais embaixo
                if melhor is None or chave > melhor[0]:
                    melhor = (chave, i0, _centro(s0))
        return None if melhor is None else (melhor[1], melhor[2])

    def _trecho_continuo(self, validos, pontos, passo_max, deitadas=None):
        """04/12: com 3 faixas vendo a linha reta no meio, a de baixo pegou o pedaco curvo de uma fita atravessada
        (a linha reta acabava logo acima dela) e o erro "perto" mandou virar. Uma linha nao pula de lado entre
        faixas vizinhas: mais inclinada que passo_max por faixa ela ja seria larga (cruzamento). Quebra as faixas
        aceitas onde o salto e maior que isso e fica o MAIOR trecho continuo (empate: o mais embaixo); as outras
        viram AUSENTE e esquecem a posicao."""
        if len(validos) < 2:
            return validos
        grupos = [[validos[0]]]
        for (ia, xa), (ib, xb) in zip(validos, validos[1:]):
            # linha deitada (D-079, D-082): distancia entre os trechos (a ponta do largo mais perto)
            a1, b1 = (deitadas or {}).get(ia, (xa, xa))
            a2, b2 = (deitadas or {}).get(ib, (xb, xb))
            salto = max(0.0, a2 - b1, a1 - b2)
            if salto > passo_max * (ib - ia):
                grupos.append([])
            grupos[-1].append((ib, xb))
        if len(grupos) == 1:
            return validos
        fica = max(grupos, key=lambda g: (len(g), -g[0][0]))
        for g in grupos:
            if g is not fica:
                for i, _ in g:
                    x, y, larg, _ = pontos[i]
                    pontos[i] = (x, y, larg, AUSENTE)
                    self.x_ant[i] = None
        return fica

    def centro_faixa(self, i, largura):
        return largura * self.centros_frac[i] if self.centros_frac else largura / 2.0

    def _escolher(self, segs, previsto, salto_max):
        melhor = min(segs, key=lambda s: abs(_centro(s) - previsto))
        pref = self.cfg["preferencia_bifurcacao"]
        if pref in ("esquerda", "direita") and len(segs) > 1:
            proximos = [s for s in segs if abs(_centro(s) - previsto) <= salto_max]
            if len(proximos) > 1:
                melhor = (min if pref == "esquerda" else max)(proximos, key=_centro)
        return melhor

    # -------------------------------------------------------------- principal
    def _antecipar(self, cinza, y0, h_roi, hf, validos, W):
        """D-093 (05/12): no fim da reta longa a curva fechada so entra na ROI ~0,1 s antes de a linha sair pela borda,
        mas ja aparece acima dela (foto 0033 das 07:56: o arco da curva entre 25 % e 31 % da altura). Sub-faixas entre
        antecipa_de x H e o topo da ROI, so para a velocidade (o rumo continua so pela ROI): segue a linha para cima a
        partir das duas faixas de cima (reta prevista, corrigida a cada sub-faixa pelo trecho achado) e devolve onde
        ela esta na sub-faixa mais alta, na escala do erro (-1..+1). Sem trecho perto da previsao (a linha sai para o
        lado): +-1 para o lado da previsao. Devolve (esse desvio, lista do desvio em cada sub-faixa de perto para longe,
        D-099); (None, None) quando nao mede (desligado, sem as 2 faixas de cima)."""
        cfg = self.cfg
        de = cfg.get("antecipa_de", 0.0)
        ya = int(cinza.shape[0] * de)
        if de <= 0 or y0 - ya < 4 or len(validos) < 2 or validos[-1][0] < self.n - 2:
            return None, None
        (i1, x1), (i2, x2) = validos[-2], validos[-1]
        yc = lambda i: y0 + h_roi - (i + 0.5) * hf
        dxdy = (x2 - x1) / (yc(i2) - yc(i1))
        faixa, _ = self.mascara_local(cinza[ya:y0])
        nsub = max(1, int(cfg.get("antecipa_faixas", 3)))
        alt = (y0 - ya) // nsub
        cx = W / 2.0
        centro = self.centro_faixa(self.n - 1, W)
        x_ant, y_ant = x2, yc(i2)
        desvios = []          # D-099: por sub-faixa, de perto para longe
        for k in range(nsub):
            yb = (y0 - ya) - k * alt
            yt = max(0, yb - alt)
            yy = ya + 0.5 * (yt + yb)
            prev = x_ant + dxdy * (yy - y_ant)
            perfil = np.count_nonzero(faixa[yt:yb], axis=0) >= max(1, int(0.35 * (yb - yt)))
            segs = segmentos_1d(perfil, cfg["largura_min_px"], cfg["gap_max_px"])
            perto = [sg for sg in segs if abs(_centro(sg) - prev) <= cfg.get("antecipa_janela_frac", 0.15) * W]
            if not perto:
                lado = 1.0 if prev >= cx else -1.0
                return lado, desvios + [lado] * (nsub - k)
            xc = _centro(min(perto, key=lambda q: abs(_centro(q) - prev)))
            desvios.append(float(np.clip((xc - centro) / cx, -1.0, 1.0)))
            dxdy = (xc - x_ant) / (yy - y_ant)
            x_ant, y_ant = xc, yy
        return float(np.clip((x_ant - centro) / cx, -1.0, 1.0)), desvios

    def mascara_preto(self, roi):
        """D-085 (18:22, fotos 0133-0157): box PRETO preenchido numa pista de linha preta. O limiar local compara cada
        ponto com o chao ao redor e, no meio de um quadrado preto grande, o "ao redor" tambem e preto: so a borda do
        box aparecia (e parecia linha). Aqui, so para o box cheio: preto = abaixo de box_escuro_rel x o branco da ROI
        (fotos: chao 110-120, linha ~50, box 31-45)."""
        branco = float(np.percentile(roi[::4, ::4], self.cfg["percentil_branco"]))
        m = (roi < self.cfg["box_escuro_rel"] * branco).astype(np.uint8) * 255
        return cv2.morphologyEx(m, cv2.MORPH_OPEN, self.kernel) if self.cfg["abertura"] else m

    def box_cheio(self, mascara, solidez=None):
        """05/12 (pista oficial): chegando pelo grampo e girando, o box branco preenchido encheu a imagem como uma
        mancha so, inclinada (fotos 0172-0176); as faixas viam "largo" em todas e ele nao era reconhecido. A
        linha, mesmo deitada, e fina; o logo do Senac e a escrita "Engenharias" tem letras cortando a mancha
        (solidez 0,91-0,95 nas fotos; o box 1,00). Retorna (sim/nao, x do centro da mancha em pixels)."""
        cfg = self.cfg
        if cfg.get("box_cheio_area_frac", 0.0) <= 0:
            return False, None
        n, rot, est, cent = cv2.connectedComponentsWithStats(mascara, connectivity=8)
        if n <= 1:
            return False, None
        k = 1 + int(np.argmax(est[1:, cv2.CC_STAT_AREA]))
        area = float(est[k, cv2.CC_STAT_AREA])
        if (area < cfg["box_cheio_area_frac"] * mascara.size
                or est[k, cv2.CC_STAT_HEIGHT] < cfg["box_cheio_altura_frac"] * mascara.shape[0]):
            return False, None
        contornos = cv2.findContours((rot == k).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]
        casca = cv2.contourArea(cv2.convexHull(max(contornos, key=cv2.contourArea)))
        if casca <= 0 or area / casca < (cfg["box_cheio_solidez"] if solidez is None else solidez):
            return False, None
        self.mancha_box = rot == k
        return True, float(cent[k][0])

    def _solidez(self, mascara):
        """(area da maior mancha / area da casca convexa dela, area da maior mancha); (0, 0) sem mancha."""
        n, rot, est, _ = cv2.connectedComponentsWithStats(mascara, connectivity=8)
        if n <= 1:
            return 0.0, 0.0
        k = 1 + int(np.argmax(est[1:, cv2.CC_STAT_AREA]))
        area = float(est[k, cv2.CC_STAT_AREA])
        contornos = cv2.findContours((rot == k).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]
        casca = cv2.contourArea(cv2.convexHull(max(contornos, key=cv2.contourArea)))
        return (area / casca if casca > 0 else 0.0), area

    def _macico_acima(self, regiao, frac_min):
        """Box preenchido: a regiao acima da borda (na largura dela) e branca em >= frac_min e a mancha e macica."""
        if regiao.size == 0 or np.count_nonzero(regiao) < frac_min * regiao.size:
            return False
        return self._solidez(regiao)[0] >= self.cfg["box_cheio_solidez"]

    def processar(self, cinza, sem_historico=False):
        """sem_historico: girando atras da linha (BUSCANDO) tudo anda rapido na imagem e o quadro anterior nao
        serve de previsao (04/12: a faixa de cima ficou presa num braco do outro lado da imagem)."""
        cfg = self.cfg
        if sem_historico:
            self.x_ant = [None] * self.n
        if cfg.get("linha_clara"):
            # 05/12 (competicao): linha BRANCA em fundo PRETO. Invertida, vira linha escura em fundo claro e todo o
            # resto (faixas, continuidade, box) vale igual. O box preenchido vira uma area escura grande.
            cinza = 255 - cinza
        H, W = cinza.shape[:2]
        y0 = int(H * cfg["inicio_roi"])
        self.idade = [a + 1 for a in self.idade]
        roi = cinza[y0:H]

        if cfg["limiar_modo"] == "local":
            mascara, limiar = self.mascara_local(roi)
        else:
            limiar = self.calcular_limiar(roi)
            a = float(cfg["suavizar_limiar"])
            if self.limiar_ant is not None and cfg["limiar_modo"] != "fixo" and a < 1.0:
                limiar = self.limiar_ant + a * (limiar - self.limiar_ant)  # evita saltos entre quadros
            self.limiar_ant = limiar
            _, mascara = cv2.threshold(roi, limiar, 255, cv2.THRESH_BINARY_INV)
        if cfg["abertura"]:
            mascara = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, self.kernel)

        h_roi = H - y0
        hf = max(1, h_roi // self.n)
        min_pix = max(1, int(round(cfg["frac_coluna"] * hf)))
        largura_larga = cfg["largura_larga_frac"] * W
        salto_max = cfg["salto_max_frac"] * W

        pontos = []
        deitadas = {}                 # faixa -> (inicio, fim) do trecho largo aceito como linha deitada (D-079)
        ultima_deitada = None
        validos = []  # (indice_faixa, x)
        varias_linhas = False
        acima_do_cruzamento = False   # 28/11: no X perto da largada, a faixa de cima pegou o braco do X
        meios_box = []                # meio entre um trecho a esquerda e um a direita (laterais do box)
        pares_box = []                # faixas onde ha esse par
        borda = None                  # 1a faixa "larga": [indice, x da linha, inicio, fim, largura da linha]
        acima = []                    # centros dos trechos estreitos acima dela
        todos = [self._segmentos_faixa(mascara, i, h_roi, hf, min_pix, cfg, W) for i in range(self.n)]
        cadeia = None
        # na largada e sempre que a visao perdeu o historico seguindo em frente (04/12: depois de 2 s seguindo reto
        # num cruzamento, a faixa de baixo pegou o pedaco curvo da fita atravessada e o robo virou para ele).
        # Girando (BUSCANDO, sem_historico) nao: ai a linha certa pode estar so na faixa de baixo.
        if (cfg["exigir_continuacao_sem_historico"] and all(x is None for x in self.x_ant)
                and (self.na_largada or not sem_historico)):
            cadeia = self._cadeia_mais_longa(todos, 2.0 * hf, W)    # entre faixas vizinhas a linha anda pouco
        for i in range(self.n):
            yb = h_roi - i * hf
            ya = max(0, yb - hf)
            segs = todos[i]
            if cadeia is not None and i < cadeia[0]:
                # pedacos estreitos que nao sobem pela imagem (fita atravessada logo a frente) saem; os largos ficam:
                # sao borda de box ou cruzamento e servem para reconhece-los (04/12: apagava a borda do box)
                ref_c = max(self.largura_ref[i] or 0.0, cfg["largura_ref_min_frac"] * W)
                segs = [s for s in segs if s[1] - s[0] + 1 > cfg["fator_largo"] * ref_c]
            varias_linhas = varias_linhas or len(segs) > 1
            previsto = self._prever(i, validos, W)
            if cadeia is not None and i == cadeia[0] and not validos:
                previsto = cadeia[1]
            tem_referencia = bool(validos) or any(x is not None for x in self.x_ant)
            estado, x, larg = AUSENTE, None, 0
            fundido = False

            if segs:
                melhor = self._escolher(segs, previsto, salto_max)
                x = _centro(melhor)
                larg = melhor[1] - melhor[0] + 1
                ref_l = self.largura_ref[i]
                if ref_l is not None:       # piso: ruido fino (fio, borda de sombra) nao vicia a referencia
                    ref_l = max(ref_l, cfg["largura_ref_min_frac"] * W)
                fundido = False
                if (tem_referencia and ref_l is not None and larg > cfg["fator_fundido"] * ref_l
                        and larg <= cfg["fator_largo"] * ref_l):
                    # 03/12: num X em angulo, a linha e o braco do X se juntam num trecho so, mais largo; o centro
                    # dele puxava o robo para o braco. A linha fica onde o trecho mais encosta na previsao.
                    x = min(max(previsto, melhor[0] + 0.5 * ref_l), melhor[1] - 0.5 * ref_l)
                    fundido = True
                # 04/12: a previsao pelo quadro anterior escolhe, mas o escolhido tem de seguir as faixas de baixo
                # deste quadro: girando atras da linha, a faixa de cima "grudou" num braco do outro lado da imagem
                espacial = self._prever_espacial(i, validos) if validos else None
                # D-081 (16:36 de 04/12): virando para a direita com a linha na borda (+0,83), no quadro seguinte a faixa
                # de baixo pegou o trecho vizinho da serpentina no meio (-0,05) e o robo foi atras dele. Entre dois
                # quadros (16 ms) a linha anda poucos px; o limite cresce a cada quadro sem ve-la (readquirir continua)
                q = cfg.get("salto_quadro_frac", 0.0)
                xq = self.x_ant[i]
                pulou = (q > 0 and xq is not None
                         and max(0.0, melhor[0] - xq, xq - melhor[1]) > min(salto_max, q * W * self.idade[i]))
                if pulou:
                    estado = AUSENTE        # outro trecho da pista: a faixa fica sem linha neste quadro
                elif tem_referencia and abs(x - previsto) > salto_max:
                    estado = AUSENTE        # salto grande: outra linha ou ruido
                elif espacial is not None and abs(x - espacial) > salto_max:
                    estado = AUSENTE
                    self.x_ant[i] = None    # solta o trecho errado: no proximo quadro a faixa se guia pelas de baixo
                elif larg > largura_larga or (ref_l is not None and larg > cfg["fator_largo"] * ref_l):
                    estado = LARGO          # linha perpendicular ou marca grande
                else:
                    estado = OK
            # laterais do box (03/12): o mais perto do centro de cada lado, estreitos e bem separados
            esq_b = [s for s in segs if _centro(s) < W * (0.5 - cfg["box_par_centro_frac"])
                     and s[1] - s[0] + 1 <= largura_larga]
            dir_b = [s for s in segs if _centro(s) > W * (0.5 + cfg["box_par_centro_frac"])
                     and s[1] - s[0] + 1 <= largura_larga]
            if esq_b and dir_b:
                xe, xd = max(_centro(s) for s in esq_b), min(_centro(s) for s in dir_b)
                meio_vazio = not any(xe < _centro(s) < xd for s in segs)
                if xd - xe >= cfg["box_par_min_frac"] * W and meio_vazio:
                    meios_box.append(0.5 * (xe + xd) - self.centro_faixa(i, W))
                    pares_box.append(i)
            # entrada do box (29/11): a linha termina numa borda perpendicular que sai para OS DOIS lados e,
            # acima do miolo dela, nada estreito continua a linha. Cruzamento, X e marca "|": a linha continua.
            # A borda inclinada (robo torto, lente) passa para a faixa de cima: os trechos largos encostados nela
            # na faixa seguinte entram na mesma borda. As laterais do box sobem perto das pontas, fora do miolo.
            ref_b = max(self.largura_ref[i] or 0.0, cfg["largura_ref_min_frac"] * W)
            largos = [s for s in segs if s[1] - s[0] + 1 > cfg["fator_largo"] * ref_b]
            estreitos = [v for v in validos if v[0] not in deitadas]   # o box se mede pela linha fina (D-082)
            if estado == LARGO and borda is None:
                borda = [i, estreitos[-1][1] if estreitos else previsto, melhor[0], melhor[1], ref_b]
            elif borda is None and largos and i <= cfg["box_faixa_max"]:
                # 04/12: a borda conta mesmo se a "linha" escolhida nesta faixa foi outra (chegando sem historico, a
                # lateral do box sobe pela imagem e era escolhida; a borda sumia e o box nao era reconhecido)
                lb = max(largos, key=lambda s: s[1] - s[0])
                borda = [i, previsto if not estreitos else estreitos[-1][1], lb[0], lb[1], ref_b]
            elif borda is not None and i > borda[0]:
                for s in segs:
                    if s[1] - s[0] + 1 > cfg["fator_largo"] * borda[4]:
                        if i == borda[0] + 1 and s[0] <= borda[3] + 8 and s[1] >= borda[2] - 8:
                            borda[2], borda[3] = min(borda[2], s[0]), max(borda[3], s[1])
                    else:
                        acima.append(_centro(s))
            # D-079 (05/12, fotos 0052-0053 das 16:05): no apice do grampo a linha fica inclinada e, na faixa de longe,
            # vira um trecho largo que sai da linha para UM lado. Como "cruzamento" ela era descartada, o erro de
            # longe caia de 0,64 para 0,04, o robo endireitava e saia pela tangente (38 das 51 perdas de 04/12 tinham
            # faixa larga nos 0,6 s antes). Pista sem cruzamentos: e a linha, no centro do trecho (a posicao media
            # dela na faixa). Borda de box e cruzamento saem para os dois lados e continuam como antes.
            # D-082 (17:39, foto 0106): virando forte, a linha atravessa a imagem na diagonal e fica larga em TODAS
            # as faixas; sem faixa estreita embaixo nada valia e o robo "perdeu" a linha com ela na frente da camera
            # (86 % dos quadros de busca das 17:39). Sem linha embaixo, o trecho largo nao macico vale; acima de uma
            # faixa deitada, so outro trecho largo que continua o de baixo (a linha subindo na diagonal).
            if (estado == LARGO and cfg.get("curva_deitada")
                    and melhor[1] - melhor[0] + 1 <= cfg["curva_deitada_max_frac"] * W):
                # a linha inclinada ocupa uma diagonal do retangulo do trecho (fotos: 0,53-0,81); placa do logo e mao
                # sao macicas (0,86-0,99)
                cheio = float(np.count_nonzero(mascara[ya:yb, melhor[0]:melhor[1] + 1])) / max(1, (yb - ya) * (larg))
                if cheio > cfg["curva_deitada_cheio_max"]:
                    aceita = False
                elif ultima_deitada is not None:
                    a0, b0 = ultima_deitada
                    aceita = max(0.0, melhor[0] - b0, a0 - melhor[1]) <= cfg["passo_max_faixas"] * hf
                elif validos:
                    xa = validos[-1][1]
                    aceita = min(xa - melhor[0], melhor[1] - xa) <= cfg["curva_deitada_curto_rel"] * ref_b
                else:
                    aceita = not acima_do_cruzamento and cfg.get("curva_deitada_sem_base", False)
                if aceita:
                    estado, x = OK, _centro(melhor)
                    fundido = True          # nao ensina a largura tipica
                    deitadas[i] = (melhor[0], melhor[1])
                    ultima_deitada = deitadas[i]
            if estado == OK and cadeia is not None and i < cadeia[0]:
                estado = AUSENTE            # abaixo da linha que sobe: so vale como borda/cruzamento (LARGO)
            if (estado == OK and (acima_do_cruzamento or (ultima_deitada is not None and i not in deitadas))
                    and cfg["ignorar_acima_cruzamento"]):
                estado = AUSENTE            # alem de um cruzamento (braco do X) ou da linha deitada (outro braco do
                                            #   grampo): nao segue
            if estado == LARGO:
                acima_do_cruzamento = True

            if estado == OK:
                # so a linha seguida ensina a largura (29/11: o que ficava alem do X/box viciava a referencia)
                if not fundido:
                    self.largura_ref[i] = larg if ref_l is None else 0.8 * ref_l + 0.2 * larg
                validos.append((i, x))
                self.x_ant[i] = x
                self.idade[i] = 0
            pontos.append((x, y0 + (ya + yb) // 2, larg, estado))

        validos = self._trecho_continuo(validos, pontos, cfg["passo_max_faixas"] * hf, deitadas)
        if len(validos) >= 2:
            self.na_largada = False
        cx = W / 2.0
        if validos:
            erro = (validos[0][1] - self.centro_faixa(validos[0][0], W)) / cx
            erro_longe = (validos[-1][1] - self.centro_faixa(validos[-1][0], W)) / cx
            inclinacao = 0.0
            if len(validos) >= 2:
                ii = np.array([v[0] for v in validos], dtype=np.float64)
                xx = np.array([v[1] for v in validos], dtype=np.float64)
                di = ii - ii.mean()
                inclinacao = float((di * (xx - xx.mean())).sum() / (di * di).sum()) / cx
            self.frames_sem_linha = 0
        else:
            erro = erro_longe = None
            inclinacao = 0.0
            self.frames_sem_linha += 1
            if self.frames_sem_linha > 3:
                self.x_ant = [None] * self.n  # permite readquirir a linha em qualquer posicao

        antecipa, antecipa_perfil = self._antecipar(cinza, y0, h_roi, hf, validos, W)

        box = False
        continua = False
        if borda is not None:
            i_b, x_b, a_b, b_b, ref_b = borda
            # metade da distancia ate a ponta mais perto (laterais do box ficam fora), no minimo 2 larguras da linha
            meio = max(0.5 * min(x_b - a_b, b_b - x_b), 2.0 * ref_b)
            continua = any(abs(c - x_b) <= meio for c in acima)
            lados = cfg["box_lados_rel"] * ref_b
            box = (not continua and i_b <= cfg["box_faixa_max"] and self.n - 1 - i_b >= 2
                   and x_b - a_b >= lados and b_b - x_b >= lados
                   and b_b - a_b + 1 >= cfg["box_largura_min_frac"] * W)   # borda do box: larga (30/11)
            # 04/12: chegando torto e deslocado, a borda de entrada aparece inclinada e cortada (curta demais).
            # Vale tambem: borda larga perto + as duas laterais (par esquerda/direita, nada entre elas) em >= 2
            # faixas acima dela. Num X ou cruzamento a linha continua entre os bracos: nao e par.
            preenchido = cfg.get("box_preenchido_frac", 0.0)
            if preenchido > 0:
                # 05/12 (box preenchido, D-069): acima da borda do box de verdade tudo e branco e macico (fotos:
                # preenchimento 0,78-0,84, solidez 1,00). Paravam como box: a placa do logo do Senac (0,82-0,84, mas
                # as letras cortam: solidez 0,76-0,92), o grampo e a escrita "Engenharias" (0,10-0,22) e uma mao (0,50)
                topo = h_roi - i_b * hf - hf
                box = box and self._macico_acima(mascara[0:max(0, topo), max(0, a_b):b_b + 1], preenchido)
            elif not box and i_b <= cfg["box_faixa_max"]:
                box = sum(1 for k in pares_box if k > i_b) >= 2   # pares so contam com o meio vazio

        n_na_mancha = 0
        if cfg.get("box_escuro_rel", 0.0) > 0:
            # D-085: box preto preenchido medido numa mascara de "preto absoluto" (a etiqueta branca do box fura a
            # mancha: solidez propria, box_escuro_solidez). Chegando, a borda do box (unica coisa que o limiar local
            # ve dele) vira "linha" (foto 0133): ponto de linha dentro da mancha e o box, nao linha
            cheio, cheio_centro = self.box_cheio(self.mascara_preto(roi), cfg["box_escuro_solidez"])
            if cheio:
                for (i, xv) in validos:
                    yb_i = h_roi - i * hf                   # todas as linhas da faixa (o canto do box pega so parte)
                    # a borda borrada do box fica fora da mancha preta (0133: trecho 87-107, mancha a partir de 116):
                    # vale o trecho inteiro (centro +- meia largura) mais box_escuro_borda_px
                    meia = 0.5 * pontos[i][2] + cfg["box_escuro_borda_px"]
                    if self.mancha_box[max(0, yb_i - hf):yb_i, max(0, int(xv - meia)):min(W, int(xv + meia) + 1)].any():
                        n_na_mancha += 1
        else:
            cheio, cheio_centro = self.box_cheio(mascara)
        if cheio and not meios_box:
            meios_box = [cheio_centro - W / 2.0]       # dentro do box preenchido: corrige para o meio da mancha

        frac_escura = float(np.count_nonzero(mascara)) / mascara.size
        return {
            "box_cheio": cheio,            # box preenchido visto de qualquer angulo: mancha grande e macica (D-068)
            "antecipa": antecipa,          # D-093: desvio da linha acima da ROI (0 = continua como vinha; None = nao mediu)
            "antecipa_perfil": antecipa_perfil,  # D-099: desvio em cada sub-faixa acima da ROI, de perto para longe
            "erro": erro,                  # -1 (esquerda) .. +1 (direita), faixa mais proxima
            "erro_longe": erro_longe,      # mesma escala, faixa valida mais distante
            "inclinacao": inclinacao,      # variacao de x por faixa (normalizada)
            "n_validos": len(validos),
            "n_deitadas": sum(1 for v in validos if v[0] in deitadas),   # D-082: o box cheio nao conta essas
            "n_na_mancha": n_na_mancha,    # D-085: pontos de linha dentro da mancha do box preto (borda dele)
            "cruzamento": any(p[3] == LARGO for p in pontos),
            # faixa larga com a linha estreita continuando acima dela, perto de onde a linha chega: cruzamento de
            # verdade (a linha deitada de uma curva ou a borda do box nao continuam). D-071
            "cruzamento_continua": bool(continua),
            "box_centro": (float(np.mean(meios_box)) / cx) if meios_box else None,   # meio entre as laterais
            "box": box,                    # a linha termina numa borda perpendicular perto (entrada do box)
            "varias_linhas": varias_linhas,
            "marca": frac_escura >= cfg["marca_frac_escura"],
            "frac_escura": frac_escura,
            "limiar": limiar,
            "pontos": pontos,
            "y0": y0,
            "mascara": mascara,
        }
