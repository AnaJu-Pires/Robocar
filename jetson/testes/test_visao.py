import unittest

import cv2
import numpy as np

from robocar.visao import DetectorLinha, segmentos_1d
from testes.sintetico import CALIBRACAO, Cena, H, W, config, curva, vertical


def detector(**ajustes):
    return DetectorLinha(config(**ajustes)["visao"], CALIBRACAO)


def aquecer(det, x, quadros=3):
    """Simula alguns quadros de reta antes do cenario (o detector usa o historico)."""
    for _ in range(quadros):
        det.processar(Cena().linha(vertical(x)).imagem())


class TestSegmentos(unittest.TestCase):

    def test_une_buracos_pequenos_e_descarta_curtos(self):
        perfil = np.array([0, 1, 1, 0, 1, 1, 0, 0, 0, 0, 1, 0], bool)
        self.assertEqual(segmentos_1d(perfil, largura_min=2, gap_max=1), [(1, 5)])

    def test_vazio(self):
        self.assertEqual(segmentos_1d(np.zeros(10, bool)), [])


class TestDeteccao(unittest.TestCase):

    def test_reta_centralizada(self):
        r = detector().processar(Cena().linha(vertical(160)).imagem())
        self.assertAlmostEqual(r["erro"], 0.0, delta=0.05)
        self.assertEqual(r["n_validos"], 4)

    def test_reta_a_direita(self):
        r = detector().processar(Cena().linha(vertical(220)).imagem())
        self.assertAlmostEqual(r["erro"], (220 - 160) / 160.0, delta=0.05)

    def test_curva_antecipada(self):
        r = detector().processar(Cena().linha(curva(160, 40)).imagem())
        self.assertLess(r["erro_longe"], r["erro"] - 0.1, "a faixa distante deve ver a curva antes")

    def test_cruzamento_perpendicular(self):
        d = detector()
        aquecer(d, 170)
        r = d.processar(Cena().linha(vertical(170)).linha([(0, 150), (W, 150)]).imagem())
        self.assertTrue(r["cruzamento"])
        self.assertAlmostEqual(r["erro"], (170 - 160) / 160.0, delta=0.05)

    def test_intersecao_em_x_segue_a_mesma_linha(self):
        d = detector()
        aquecer(d, 160)
        r = d.processar(Cena().linha(vertical(160)).linha([(60, H), (260, 0)]).imagem())
        self.assertAlmostEqual(r["erro"], 0.0, delta=0.08)
        self.assertAlmostEqual(r["erro_longe"], 0.0, delta=0.08)

    def test_sem_linha(self):
        r = detector().processar(Cena().imagem())
        self.assertIsNone(r["erro"])
        self.assertEqual(r["n_validos"], 0)

    def test_marca_grande_sinalizada_e_linha_comum_nao(self):
        # marca grande (box pintado) so e "escura" no limiar unico: no modo local ela vira o proprio fundo
        com_marca = detector(limiar_modo="adaptativo").processar(
            Cena().linha(vertical(160)).retangulo((40, 90), (280, H)).imagem())
        so_linha = detector(limiar_modo="adaptativo").processar(Cena().linha(vertical(160)).imagem())
        self.assertTrue(com_marca["marca"])
        self.assertFalse(so_linha["marca"])


class TestIluminacao(unittest.TestCase):
    """O limiar adaptativo deve funcionar onde o limiar fixo do codigo original (60,5) falha."""

    def _cenario(self, brilho, cor_linha):
        return Cena(brilho=brilho).linha(vertical(150), cor=cor_linha).imagem()

    def _detecta(self, r):
        return r["erro"] is not None and abs(r["erro"] + 0.0625) < 0.05 and r["n_validos"] >= 3

    def test_pouca_luz(self):
        img = self._cenario(70, 14)
        self.assertTrue(self._detecta(detector().processar(img)))
        self.assertFalse(self._detecta(detector(limiar_modo="fixo", limiar_fixo=60.5).processar(img)))

    def test_exposicao_alta(self):
        img = self._cenario(250, 130)
        self.assertTrue(self._detecta(detector().processar(img)))
        self.assertFalse(self._detecta(detector(limiar_modo="fixo", limiar_fixo=60.5).processar(img)))

    def test_sombra_lateral(self):
        img = Cena(gradiente=(0.45, 1.0)).linha(vertical(80)).imagem()
        r = detector().processar(img)
        self.assertAlmostEqual(r["erro"], -0.5, delta=0.05)


class TestLimiarLocal(unittest.TestCase):
    """Caso real de 28/11/2026: os cantos de baixo (lente grande-angular) e as sombras viravam "linha" e o
    robo perseguia o canto, girando. O modo local compara cada pixel com o chao ao redor."""

    @staticmethod
    def _vinheta(img, forca=0.75):
        H, W = img.shape
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2.0) / (W / 2.0)) ** 2 + ((yy - H * 0.3) / H) ** 2)
        return np.clip(img.astype(np.float32) * np.clip(1.0 - forca * np.maximum(r - 0.55, 0) * 1.6, 0.15, 1),
                       0, 255).astype(np.uint8)

    def test_cantos_escuros_nao_viram_linha(self):
        img = self._vinheta(Cena(brilho=160).linha(vertical(170), cor=56).imagem())
        global_ = detector(limiar_modo="adaptativo").processar(img)
        local = detector(limiar_modo="local").processar(img)
        self.assertAlmostEqual(local["erro"], 10 / 160.0, delta=0.05)
        self.assertGreaterEqual(local["n_validos"], 3)
        self.assertLess(local["frac_escura"], 0.15)
        self.assertGreater(global_["frac_escura"], local["frac_escura"] + 0.1, "o modo antigo pegava os cantos")

    def test_sombra_grande_nao_vira_linha(self):
        cena = Cena(brilho=160).linha(vertical(100), cor=56)
        cena.img[110:, 190:] *= 0.55                      # sombra grande (mao/robo) do lado direito
        r = detector(limiar_modo="local").processar(cena.imagem())
        self.assertAlmostEqual(r["erro"], -60 / 160.0, delta=0.05)
        self.assertLess(r["frac_escura"], 0.15)

    def test_cruzamento_e_x_continuam_na_mesma_linha(self):
        d = detector(limiar_modo="local")
        cruz = Cena(brilho=160).linha(vertical(160), cor=56).linha([(0, 140), (320, 140)], cor=56).imagem()
        self.assertAlmostEqual(d.processar(cruz)["erro"], 0.0, delta=0.06)
        d = detector(limiar_modo="local")
        x = Cena(brilho=160).linha(vertical(160), cor=56).linha([(60, 180), (260, 60)], cor=56).imagem()
        self.assertAlmostEqual(d.processar(x)["erro"], 0.0, delta=0.06)

    def test_cruzamento_continua_so_quando_a_linha_segue_acima(self):
        # D-071: cruzamento de verdade = a linha continua do outro lado da faixa larga; curva deitada e box nao
        def ver(cena):
            d = detector(limiar_modo="local")
            for _ in range(5):
                d.processar(Cena(brilho=160).linha(vertical(160), cor=56, espessura=20).imagem())
            return d.processar(cena.imagem())
        cruz = Cena(brilho=160).linha(vertical(160), cor=56, espessura=20).linha([(0, 140), (320, 140)], cor=56)
        x = Cena(brilho=160).linha(vertical(160), cor=56, espessura=20).linha([(40, 175), (300, 100)], cor=56)
        curva = (Cena(brilho=160).linha([(160, 180), (160, 140)], cor=56, espessura=20)
                 .linha([(160, 140), (320, 135)], cor=56, espessura=20))
        box = (Cena(brilho=160).linha([(160, 180), (160, 148)], cor=56, espessura=20)
               .linha([(70, 148), (250, 148)], cor=56, espessura=14).linha([(70, 148), (60, 0)], cor=56, espessura=14)
               .linha([(250, 148), (260, 0)], cor=56, espessura=14))
        self.assertTrue(ver(cruz)["cruzamento_continua"])
        self.assertTrue(ver(x)["cruzamento_continua"])
        self.assertFalse(ver(curva)["cruzamento_continua"])
        self.assertFalse(ver(box)["cruzamento_continua"])


class TestCurvaDeitada(unittest.TestCase):
    """D-079 (05/12, fotos 0052-0053 das 16:05): no apice do grampo a linha inclinada vira um trecho largo na faixa de
    longe; tratada como cruzamento, o erro de longe caia de 0,64 para 0,04 e o robo saia pela tangente."""

    @staticmethod
    def _grampo(k):                     # k: 0 = quase reta .. 1 = deitada, virando para a direita
        return [(165, 180), (170, 150), (170 + 25 * k, 125), (175 + 60 * k, 110 - 8 * k), (175 + 145 * k, 100 - 10 * k)]

    def _entrar_no_grampo(self, ligado):
        d = detector(curva_deitada=ligado)
        for k in (0, 0.25, 0.5, 0.75):
            d.processar(Cena().linha(self._grampo(k), espessura=14).imagem())
        return d.processar(Cena().linha(self._grampo(1), espessura=14).imagem())

    def test_linha_deitada_no_grampo_e_a_curva(self):
        antes, depois = self._entrar_no_grampo(False), self._entrar_no_grampo(True)
        self.assertTrue(antes["cruzamento"])
        self.assertLess(antes["erro_longe"], 0.3)
        self.assertFalse(depois["cruzamento"])
        self.assertGreater(depois["erro_longe"], 0.6)       # a curva continua a vista
        self.assertAlmostEqual(depois["erro"], antes["erro"], delta=0.02)

    def test_cruzamento_e_placa_macica_continuam_largos(self):
        for ligado in (False, True):
            d = detector(curva_deitada=ligado)
            aquecer(d, 170)
            r = d.processar(Cena().linha(vertical(170)).linha([(0, 120), (W, 120)]).imagem())
            self.assertTrue(r["cruzamento"])                 # sai para os dois lados
            self.assertAlmostEqual(r["erro_longe"], r["erro"], delta=0.02)
            d = detector(curva_deitada=ligado)
            aquecer(d, 160)
            r = d.processar(Cena().linha(vertical(160)).retangulo((152, 84), (270, 132)).imagem())
            self.assertTrue(r["cruzamento"])                 # placa do logo: de um lado so, mas macica
            self.assertAlmostEqual(r["erro_longe"], r["erro"], delta=0.02)


    def test_linha_na_diagonal_em_todas_as_faixas(self):
        # D-082 (17:39, foto 0106): virando forte, a linha atravessa a imagem na diagonal e e larga em todas as faixas
        def ver(**aj):
            d = detector(curva_deitada=True, **aj)
            aquecer(d, 170)                                 # vinha seguindo; a linha some por baixo ao virar
            return d.processar(Cena().linha([(330, 200), (-10, 70)], espessura=16).imagem())
        sem, com = ver(), ver(curva_deitada_sem_base=True)
        self.assertIsNone(sem["erro"])
        self.assertIsNotNone(com["erro"])
        self.assertLess(com["erro_longe"], com["erro"] - 0.3)   # a linha sobe para a esquerda: virar a esquerda
        self.assertEqual(com["n_deitadas"], com["n_validos"])

    def test_placa_macica_sem_base_nao_e_linha(self):
        d = detector(curva_deitada=True, curva_deitada_sem_base=True, limiar_modo="adaptativo", linha_clara=True)
        for _ in range(3):                                  # competicao: linha branca em fundo preto
            d.processar(Cena(brilho=30).linha(vertical(160), cor=220).imagem())
        r = d.processar(Cena(brilho=30).retangulo((100, 84), (220, 180), cor=220).imagem())
        self.assertIsNone(r["erro"])


class TestSaltoEntreQuadros(unittest.TestCase):
    """D-081 (16:36 de 04/12): com a linha na borda direita, no quadro seguinte a faixa de baixo pegou o trecho vizinho
    da serpentina no meio da imagem e o robo foi atras dele."""

    def test_trecho_vizinho_nao_e_pego_de_um_quadro_para_o_outro(self):
        for ligado, esperado_pega in ((0.0, True), (0.12, False)):
            d = detector(salto_quadro_frac=ligado)
            aquecer(d, 250)
            r = d.processar(Cena().linha(vertical(160)).imagem())     # a linha da borda sumiu; o vizinho no meio
            pegou = r["erro"] is not None and abs(r["erro"]) < 0.1
            self.assertEqual(pegou, esperado_pega)

    def test_linha_andando_rapido_continua_e_readquire_depois(self):
        d = detector(salto_quadro_frac=0.12)
        aquecer(d, 160)
        for x in range(170, 260, 15):                       # 15 px por quadro: curva rapida
            r = d.processar(Cena().linha(vertical(x)).imagem())
            self.assertAlmostEqual(r["erro"], (x - 160) / 160.0, delta=0.06)
        for _ in range(6):                                  # so o outro trecho a vista: alguns quadros depois vale
            r = d.processar(Cena().linha(vertical(120)).imagem())
        self.assertAlmostEqual(r["erro"], -0.25, delta=0.06)


class TestBoxPretoPreenchido(unittest.TestCase):
    """D-085 (18:22, foto 0133): box PRETO preenchido numa pista de linha preta. O limiar local so via a borda do box
    (o "chao ao redor" no meio dele tambem e preto) e ela parecia linha."""

    def _cena(self):
        c = Cena().retangulo((40, 60), (280, 165), cor=30)          # box preto: ~0,6 da regiao (foto 0133: 0,59)
        c.retangulo((140, 95), (180, 115), cor=200)                  # etiqueta branca no meio
        return c.linha([(160, H), (160, 150)], cor=50).imagem()      # a linha chega nele

    def test_reconhecido_pela_mascara_de_preto(self):
        r = detector(box_cheio_area_frac=0.45).processar(self._cena())
        self.assertFalse(r["box_cheio"])                             # mascara local: so a borda
        r = detector(box_cheio_area_frac=0.45, box_escuro_rel=0.45, box_escuro_solidez=0.85).processar(self._cena())
        self.assertTrue(r["box_cheio"])
        self.assertEqual(r["n_validos"] - r["n_deitadas"] - r["n_na_mancha"], 0)   # a borda do box nao e linha

    def test_linha_e_sombra_nao_sao_box(self):
        d = detector(box_cheio_area_frac=0.45, box_escuro_rel=0.45, box_escuro_solidez=0.85)
        for img in (Cena().linha(curva(160, 60)).imagem(),
                    Cena(gradiente=(0.55, 1.0)).linha(vertical(200)).imagem()):
            r = d.processar(img)
            self.assertFalse(r["box_cheio"])
            self.assertIsNotNone(r["erro"])


class TestEntradaDoBox(unittest.TestCase):
    """29/11/2026: a linha termina na borda de um box desenhado com fita; dentro dele o contorno virava
    "linha" e o robo seguia a lateral ate a parede. A entrada do box tem de ser reconhecida."""

    def _rodar(self, cena, quadros=3):
        d = detector(limiar_modo="local")
        for _ in range(5):                                   # vinha seguindo a reta no centro
            d.processar(Cena(brilho=160).linha(vertical(160), cor=56, espessura=20).imagem())
        for _ in range(quadros):
            r = d.processar(cena.imagem())
        return r

    def test_linha_termina_no_contorno_do_box(self):
        cena = (Cena(brilho=160).linha([(160, 180), (160, 148)], cor=56, espessura=20)
                .linha([(70, 148), (250, 148)], cor=56, espessura=14)      # borda de entrada
                .linha([(70, 148), (60, 0)], cor=56, espessura=14)         # laterais
                .linha([(250, 148), (260, 0)], cor=56, espessura=14))
        r = self._rodar(cena)
        self.assertTrue(r["box"])

    def test_cruzamento_nao_e_box(self):
        cena = Cena(brilho=160).linha(vertical(160), cor=56, espessura=20).linha([(40, 148), (280, 148)], cor=56)
        self.assertFalse(self._rodar(cena)["box"])

    def test_marca_curta_nao_e_box(self):
        cena = Cena(brilho=160).linha(vertical(160), cor=56, espessura=20).linha([(110, 150), (210, 150)], cor=56)
        self.assertFalse(self._rodar(cena)["box"])

    def test_curva_para_um_lado_nao_e_box(self):
        cena = (Cena(brilho=160).linha([(160, 180), (160, 148)], cor=56, espessura=20)
                .linha([(160, 148), (320, 148)], cor=56, espessura=20))
        self.assertFalse(self._rodar(cena)["box"])

    def test_borda_curta_nao_e_box(self):
        # 30/11: "box" falso no meio da pista; a borda do box de verdade ocupa 2/3 da imagem
        cena = (Cena(brilho=160).linha([(160, 180), (160, 148)], cor=56, espessura=20)
                .linha([(115, 148), (205, 148)], cor=56, espessura=14))
        self.assertFalse(self._rodar(cena)["box"])

    def test_chegando_torto_e_deslocado_pelas_laterais(self):
        # 04/12: a borda de entrada apareceu inclinada e cortada (curta); as duas laterais subiam dos lados
        d = detector(limiar_modo="local")
        for _ in range(5):
            d.processar(Cena(brilho=160).linha(vertical(185), cor=56, espessura=20).imagem())
        cena = (Cena(brilho=160).linha([(185, 180), (185, 172)], cor=56, espessura=20)
                .linha([(140, 172), (225, 160)], cor=56, espessura=14)        # entrada: curta e torta
                .linha([(40, 180), (60, 0)], cor=56, espessura=14)            # lateral esquerda
                .linha([(225, 160), (245, 0)], cor=56, espessura=14))         # lateral direita
        for _ in range(3):
            r = d.processar(cena.imagem())
        self.assertTrue(r["box"])

    def test_box_longe_ainda_nao_conta(self):
        # borda na faixa de cima: sem faixas acima para conferir se a linha continua
        cena = (Cena(brilho=160).linha([(160, 180), (160, 96)], cor=56, espessura=20)
                .linha([(70, 96), (250, 96)], cor=56, espessura=14))
        self.assertFalse(self._rodar(cena)["box"])


class TestOutroTrecho(unittest.TestCase):
    """03/12: o robo pulou da linha (indo para a borda direita) para outro trecho da pista a esquerda."""

    def test_faixa_sem_historico_nao_pega_outra_linha_longe(self):
        d = detector(limiar_modo="local")
        for _ in range(3):   # linha subindo pela direita, so nas faixas de cima
            d.processar(Cena(brilho=160).linha([(300, 120), (300, 0)], cor=56, espessura=20).imagem())
        r = d.processar(Cena(brilho=160).linha([(300, 120), (300, 0)], cor=56, espessura=20)
                        .linha([(60, 180), (60, 140)], cor=56, espessura=20).imagem())
        self.assertGreater(r["erro"], 0.5, "a linha da esquerda e outro trecho")

    def test_laterais_do_box_dao_o_meio(self):
        cena = (Cena(brilho=160).linha([(60, 180), (70, 80)], cor=56, espessura=14)
                .linha([(280, 180), (270, 80)], cor=56, espessura=14))
        r = detector(limiar_modo="local").processar(cena.imagem())
        self.assertAlmostEqual(r["box_centro"], (170 - 160) / 160.0, delta=0.03)

    def test_sem_par_de_laterais(self):
        r = detector(limiar_modo="local").processar(Cena(brilho=160).linha(vertical(160), cor=56).imagem())
        self.assertIsNone(r["box_centro"])


class TestXEmAngulo(unittest.TestCase):
    """03/12: num X em angulo, a linha e o braco se juntaram num trecho so e o centro dele puxou o robo para o
    braco (ele virou e voltou ao inicio da pista). Tem de seguir reto pela linha."""

    def test_passa_reto_pelo_x_chegando(self):
        d = detector(limiar_modo="local")
        for _ in range(4):
            d.processar(Cena(brilho=160).linha(vertical(160), cor=56, espessura=20).imagem())
        piores = []
        for yc in range(0, 200, 6):          # o cruzamento vem de longe ate passar por baixo do robo
            braco = [(160 - 0.7 * 220, yc + 220), (160 + 0.7 * 220, yc - 220)]
            cena = Cena(brilho=160).linha(vertical(160), cor=56, espessura=20).linha(
                [(int(x), int(y)) for x, y in braco], cor=56, espessura=20)
            r = d.processar(cena.imagem())
            if r["erro"] is not None:
                piores.append(max(abs(r["erro"]), abs(r["erro_longe"])))
        self.assertTrue(piores)
        self.assertLess(max(piores), 0.12, "seguiu o braco do X")

    def test_girando_a_faixa_de_cima_nao_gruda_em_outro_trecho(self):
        # 04/12: girando, a faixa de cima pegou um braco do outro lado da imagem e o quadro anterior a prendia la
        d = detector(limiar_modo="local")
        d.processar(Cena(brilho=160).linha([(290, 108), (290, 84)], cor=56, espessura=20).imagem(), sem_historico=True)
        cena = (Cena(brilho=160).linha([(45, 180), (45, 0)], cor=56, espessura=20)
                .linha([(290, 110), (290, 0)], cor=56, espessura=20))
        r = d.processar(cena.imagem(), sem_historico=True)
        self.assertLess(r["erro"], -0.5)
        self.assertLess(r["erro_longe"], -0.5, "a faixa de cima ficou no outro trecho")

    def test_largada_logo_antes_do_cruzamento(self):
        # 04/12: a faixa de baixo so via os dois pedacos da fita atravessada (em arco, pela lente) e o robo
        # seguia um deles. Tem de pegar a linha que sobe pela imagem.
        arco = [(x, int(185 - 0.0016 * (x - 160) ** 2)) for x in range(0, 321, 8)]
        cena = (Cena(brilho=160).linha([(160, 150), (160, 0)], cor=56, espessura=20)
                .linha(arco, cor=56, espessura=16))
        r = detector(limiar_modo="local").processar(cena.imagem())
        self.assertIsNotNone(r["erro"])
        self.assertLess(abs(r["erro"]), 0.15)
        self.assertLess(abs(r["erro_longe"]), 0.15)

    def test_depois_do_cruzamento_sem_historico_segue_a_linha_que_sobe(self):
        # 04/12: seguindo reto 2 s no cruzamento, a visao perdeu o historico; ao voltar, a faixa de baixo pegou
        # o pedaco curvo da fita atravessada (a direita) e o robo virou para la
        d = detector(limiar_modo="local")
        for _ in range(3):
            d.processar(Cena(brilho=160).linha(vertical(160), cor=56, espessura=20).imagem())
        for _ in range(5):                                     # sem linha: perde o historico
            d.processar(Cena(brilho=160).imagem())
        arco = [(x, int(200 - 0.0016 * (x - 160) ** 2)) for x in range(0, 321, 8)]
        cena = (Cena(brilho=160).linha([(160, 165), (160, 0)], cor=56, espessura=20)
                .linha(arco, cor=56, espessura=16))
        r = d.processar(cena.imagem())
        self.assertLess(abs(r["erro"]), 0.15)

    def test_girando_nao_usa_a_cadeia(self):
        # no giro a linha certa pode aparecer so embaixo: nada de trocar pela que sobe
        d = detector(limiar_modo="local")
        d.na_largada = False
        cena = (Cena(brilho=160).linha([(60, 180), (60, 150)], cor=56, espessura=20)
                .linha([(250, 150), (250, 0)], cor=56, espessura=20))
        r = d.processar(cena.imagem(), sem_historico=True)
        self.assertLess(r["erro"], -0.4)

    def test_faixa_de_baixo_no_pedaco_da_fita_curva(self):
        # 04/12 (foto da equipe): 3 faixas com a linha reta no meio; a reta acaba logo acima da faixa de baixo, que
        # so ve os pedacos da fita curva nos cantos. O erro "perto" vinha do pedaco da direita (+0,68) e ele virava.
        d = detector(limiar_modo="local")
        for _ in range(4):
            d.processar(Cena(brilho=160).linha(vertical(183), cor=56, espessura=20).imagem())
        cena = (Cena(brilho=160).linha([(183, 150), (183, 0)], cor=56, espessura=20)
                .linha([(262, 174), (278, 170)], cor=56, espessura=20))      # pedaco da fita curva, embaixo
        for _ in range(3):
            r = d.processar(cena.imagem())
        self.assertLess(abs(r["erro"]), 0.25, "seguiu o pedaco da fita curva (sem a regra: +0,65)")
        self.assertLess(abs(r["erro_longe"]), 0.25)

    def test_curva_continua_nao_e_quebrada(self):
        # linha em diagonal continua: todas as faixas ficam
        d = detector(limiar_modo="local")
        cena = Cena(brilho=160).linha([(100, 180), (220, 0)], cor=56, espessura=20)
        for _ in range(3):
            r = d.processar(cena.imagem())
        self.assertEqual(r["n_validos"], 4)

    def test_alinhamento_muda_o_centro(self):
        d = DetectorLinha(config(limiar_modo="local")["visao"], CALIBRACAO,
                          {"centro_faixas_frac": [0.55, 0.56, 0.57, 0.58]})
        r = d.processar(Cena(brilho=160).linha([(176, 180), (186, 80)], cor=56, espessura=20).imagem())
        self.assertAlmostEqual(r["erro"], 0.0, delta=0.04)
        self.assertAlmostEqual(r["erro_longe"], 0.0, delta=0.04)


class TestLinhaClara(unittest.TestCase):
    """05/12 (competicao): linha BRANCA em fundo PRETO e box BRANCO preenchido."""

    def _det(self):
        return detector(limiar_modo="adaptativo", linha_clara=True)

    def test_reta_e_curva_brancas(self):
        for cena, esperado in ((Cena(brilho=30).linha(vertical(170), cor=220, espessura=20), 10 / 160.0),
                               (Cena(brilho=30).linha([(160, 180), (170, 120), (220, 60), (300, 20)], cor=220,
                                                      espessura=20), None)):
            d = self._det()
            for _ in range(3):
                r = d.processar(cena.imagem())
            self.assertGreaterEqual(r["n_validos"], 3)
            if esperado is not None:
                self.assertAlmostEqual(r["erro"], esperado, delta=0.05)

    def test_box_preenchido(self):
        d = self._det()
        for _ in range(5):
            d.processar(Cena(brilho=30).linha(vertical(160), cor=220, espessura=20).imagem())
        longe = Cena(brilho=30).linha([(160, 180), (160, 110)], cor=220, espessura=20).retangulo((60, 0), (260, 110), cor=220)
        self.assertFalse(d.processar(longe.imagem())["box"])
        perto = Cena(brilho=30).linha([(160, 180), (160, 152)], cor=220, espessura=20).retangulo((60, 0), (260, 152), cor=220)
        self.assertTrue(d.processar(perto.imagem())["box"])

    def _cheio(self, cena):
        d = detector(limiar_modo="adaptativo", linha_clara=True, box_cheio_area_frac=0.30)
        for _ in range(3):
            r = d.processar(cena.imagem())
        return r

    def test_box_preenchido_visto_de_lado_no_giro(self):
        # 05/12 (pista oficial, fotos 0172-0176): o box branco enche a imagem como um trapezio inclinado
        cena = Cena(brilho=30)
        cv2.fillPoly(cena.img, [np.array([(40, 180), (230, 180), (210, 75), (80, 85)], np.int32)], 220.0)
        r = self._cheio(cena)
        self.assertTrue(r["box_cheio"])
        self.assertLess(r["box_centro"], 0)            # a mancha esta a esquerda do meio

    def test_linha_curva_e_logo_com_letras_nao_sao_box_cheio(self):
        curva = Cena(brilho=30).linha([(60, 180), (120, 120), (240, 100), (300, 160)], cor=220, espessura=26)
        self.assertFalse(self._cheio(curva)["box_cheio"])
        logo = Cena(brilho=30).retangulo((40, 70), (260, 180), cor=220)
        for x in (70, 130, 190):                        # letras pretas cortando as bordas (logo do Senac)
            logo.retangulo((x, 120), (x + 30, 180), cor=30).retangulo((x + 15, 70), (x + 40, 105), cor=30)
        self.assertFalse(self._cheio(logo)["box_cheio"])

    def _seguir_e_ver(self, cena, **ajustes):
        d = detector(limiar_modo="adaptativo", linha_clara=True, **ajustes)
        for _ in range(5):
            d.processar(Cena(brilho=30).linha(vertical(160), cor=220, espessura=20).imagem())
        return d.processar(cena.imagem())

    def test_box_preenchido_exige_branco_macico_acima_da_borda(self):
        # D-069: box de verdade = borda de entrada com tudo branco e macico acima dela
        perto = Cena(brilho=30).linha([(160, 180), (160, 152)], cor=220, espessura=20).retangulo((60, 0), (260, 152), cor=220)
        self.assertTrue(self._seguir_e_ver(perto, box_preenchido_frac=0.6)["box"])

    def test_logo_com_letras_e_curva_deitada_nao_sao_box(self):
        # 05/12: a placa do logo do Senac (letras pretas cortando) e o grampo (linha deitada, nada acima) paravam
        logo = Cena(brilho=30).linha([(160, 180), (160, 152)], cor=220, espessura=20).retangulo((40, 0), (280, 152), cor=220)
        for x in (60, 230):                             # letras dos lados (o meio acima da borda fica branco)
            logo.retangulo((x, 95), (x + 22, 125), cor=30)
        grampo = Cena(brilho=30).linha([(160, 180), (160, 150), (40, 145)], cor=220, espessura=20).linha(
            [(160, 150), (280, 145)], cor=220, espessura=20)
        for cena in (logo, grampo):
            self.assertTrue(self._seguir_e_ver(cena)["box"])     # a regra do box vazado parava
            self.assertFalse(self._seguir_e_ver(cena, box_preenchido_frac=0.6)["box"])

    def test_box_cheio_desligado_por_padrao(self):
        cena = Cena(brilho=30).retangulo((40, 70), (260, 180), cor=220)
        d = detector(limiar_modo="adaptativo", linha_clara=True)
        self.assertFalse(d.processar(cena.imagem())["box_cheio"])

    def test_linha_escura_nao_e_vista_com_linha_clara(self):
        r = self._det().processar(Cena(brilho=200).linha(vertical(160), cor=40).imagem())
        self.assertIsNone(r["erro"])


class TestRejunte(unittest.TestCase):
    """29/11/2026: piso de ceramica - rejunte e veios sao riscos finos; nao podem virar "a linha"."""

    def test_risco_fino_sozinho_nao_e_linha(self):
        d = detector(limiar_modo="local")
        cena = Cena(brilho=160).linha([(230, 180), (200, 60)], cor=70, espessura=4)
        for _ in range(3):
            r = d.processar(cena.imagem())
        self.assertIsNone(r["erro"])

    def test_linha_ao_lado_do_rejunte(self):
        d = detector(limiar_modo="local")
        cena = (Cena(brilho=160).linha(vertical(150), cor=56, espessura=20)
                .linha([(200, 180), (320, 60)], cor=70, espessura=4))
        for _ in range(3):
            r = d.processar(cena.imagem())
        self.assertAlmostEqual(r["erro"], -10 / 160.0, delta=0.05)
        self.assertGreaterEqual(r["n_validos"], 3)


class TestReferenciaDeLargura(unittest.TestCase):

    def test_ruido_fino_nao_faz_a_linha_virar_larga(self):
        # esperando a largada, um fio/borda fina (4 px) vira "a linha" e a referencia de largura fica fina;
        # depois a linha de verdade (~20 px) nao pode ser tomada por cruzamento
        d = detector(limiar_modo="local")
        for _ in range(10):
            d.processar(Cena(brilho=160).linha(vertical(160), cor=56, espessura=4).imagem())
        r = d.processar(Cena(brilho=160).linha(vertical(160), cor=56, espessura=20).imagem())
        self.assertFalse(r["cruzamento"])
        self.assertGreaterEqual(r["n_validos"], 3)


class TestCalibracaoRuim(unittest.TestCase):
    """Caso real de 22/11/2026: calibracao 106/66 (razao 0,81) e fita brilhante. Com um reflexo claro
    na imagem, o limiar (81 % do "branco") ficava acima do chao: o chao virava "escuro" e a linha sumia."""

    CAL_RUIM = {"branco": 106.0, "preto": 66.0, "limiar": 86.0, "razao": 0.81}

    def _cena(self):
        # chao 150, reflexo 200 na lateral direita (eleva o "branco"), fita acinzentada (90) em x = 120
        return Cena(brilho=150).retangulo((260, 0), (319, H), cor=200).linha(vertical(120), cor=90).imagem()

    def test_razao_da_calibracao_e_limitada(self):
        det = DetectorLinha(config()["visao"], self.CAL_RUIM)
        self.assertAlmostEqual(det.razao_calibrada, 0.81)
        self.assertAlmostEqual(det.razao, 0.70)

    def test_linha_encontrada_com_a_razao_limitada(self):
        r = DetectorLinha(config()["visao"], self.CAL_RUIM).processar(self._cena())
        self.assertIsNotNone(r["erro"])
        self.assertAlmostEqual(r["erro"], -0.25, delta=0.05)
        self.assertFalse(r["cruzamento"])

    def test_sem_limite_o_chao_vira_linha(self):
        det = DetectorLinha(config(razao_max=1.0, limiar_modo="adaptativo")["visao"], self.CAL_RUIM)
        r = det.processar(self._cena())
        self.assertTrue(r["erro"] is None or r["cruzamento"] or abs(r["erro"] + 0.25) > 0.05)


class TestSuavizacaoDoLimiar(unittest.TestCase):

    def test_limiar_muda_aos_poucos(self):            # suavizacao: so no modo de limiar unico
        det = detector(limiar_modo="adaptativo")
        claro = det.processar(Cena(brilho=200).linha(vertical(160)).imagem())["limiar"]
        escuro = det.processar(Cena(brilho=120).linha(vertical(160)).imagem())["limiar"]
        cru = detector(limiar_modo="adaptativo").processar(Cena(brilho=120).linha(vertical(160)).imagem())["limiar"]
        self.assertGreater(escuro, cru)       # nao pulou direto para o valor novo
        self.assertLess(escuro, claro)        # mas ja andou na direcao certa

    def test_sem_suavizacao(self):
        det = detector(suavizar_limiar=1.0)
        det.processar(Cena(brilho=200).linha(vertical(160)).imagem())
        escuro = det.processar(Cena(brilho=120).linha(vertical(160)).imagem())["limiar"]
        cru = detector().processar(Cena(brilho=120).linha(vertical(160)).imagem())["limiar"]
        self.assertAlmostEqual(escuro, cru)


if __name__ == "__main__":
    unittest.main()


class TestAntecipaCurva(unittest.TestCase):
    """D-093 (05/12): a curva fechada do fim da reta longa so entrava na ROI ~0,1 s antes da linha sair pela direita.
    A faixa acima da ROI (antecipa_de ate inicio_roi) segue a linha para cima e diz onde ela esta mais longe."""

    def test_desligado_por_padrao(self):
        self.assertIsNone(detector().processar(Cena().linha(vertical(160)).imagem())["antecipa"])

    def test_reta_fica_no_meio(self):
        r = detector(antecipa_de=0.25).processar(Cena().linha(vertical(160)).imagem())
        self.assertLess(abs(r["antecipa"]), 0.1)
        r = detector(antecipa_de=0.25).processar(Cena().linha([(140, H), (180, 0)]).imagem())   # reta torta
        self.assertLess(abs(r["antecipa"]), 0.1)

    def test_curva_fechada_acima_da_roi(self):
        d = detector(antecipa_de=0.25)
        grampo = d.processar(Cena().linha([(160, H), (160, 78), (200, 62), (300, 50)]).imagem())
        self.assertGreater(grampo["antecipa"], 0.4)                  # foto 0033 das 07:56: 0,34
        self.assertLess(abs(grampo["erro"]), 0.1)                    # na ROI ainda e reta
        suave = d.processar(Cena().linha(curva(160, 200)).imagem())
        self.assertLess(suave["antecipa"], grampo["antecipa"] / 2)

    def test_perfil_por_sub_faixa(self):
        # D-099: o desvio em cada sub-faixa acima da ROI, de perto para longe (o controle olha mais alto quanto mais
        # rapido): na reta todas no meio; no grampo cresce para longe
        self.assertIsNone(detector().processar(Cena().linha(vertical(160)).imagem())["antecipa_perfil"])
        d = detector(antecipa_de=0.02, antecipa_faixas=6)
        reta = d.processar(Cena().linha(vertical(160)).imagem())["antecipa_perfil"]
        self.assertEqual(len(reta), 6)
        self.assertLess(max(abs(x) for x in reta), 0.1)
        d = detector(antecipa_de=0.02, antecipa_faixas=6)
        r = d.processar(Cena().linha([(160, H), (160, 50), (200, 30), (300, 15)]).imagem())
        perfil = r["antecipa_perfil"]
        self.assertLess(abs(r["erro"]), 0.1)                         # na ROI ainda e reta
        self.assertLess(max(abs(x) for x in perfil[:2]), 0.1)        # logo acima da ROI tambem
        self.assertGreater(perfil[-1], 0.4)                          # la em cima, o grampo
        self.assertAlmostEqual(perfil[-1], r["antecipa"])
