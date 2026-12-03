"""Calibracao das distancias a partir do eixo (chassi novo, 02/12/2026, D-050)."""
import unittest

import numpy as np

import calibrar_distancias
from robocar import distancias
from robocar.visao import DetectorLinha
from testes.sintetico import CALIBRACAO, Cena, config, vertical


def modelo_real(y):
    """Chao plano visto em perspectiva: distancia (cm) da linha y da imagem de 180 linhas."""
    return 8.0 + 2400.0 / (y + 40.0)


class TestFitaAtravessada(unittest.TestCase):

    def _mascara(self, cena):
        return distancias.mascara_escuro(cena.imagem())

    def test_acha_o_centro_da_fita(self):
        for y in (40, 95, 150, 172):
            m = self._mascara(Cena(brilho=160).linha([(0, y), (320, y)], cor=56, espessura=12))
            self.assertAlmostEqual(distancias.linha_atravessada(m), y, delta=1.5)

    def test_fita_em_arco_mede_no_meio(self):
        # a lente grande-angular curva a fita: o que vale e o meio da imagem
        pts = [(x, int(120 + 0.0006 * (x - 160) ** 2)) for x in range(0, 321, 8)]
        m = self._mascara(Cena(brilho=160).linha(pts, cor=56, espessura=12))
        self.assertAlmostEqual(distancias.linha_atravessada(m), 120, delta=2.0)

    def test_sem_fita(self):
        self.assertIsNone(distancias.linha_atravessada(distancias.mascara_escuro(Cena(brilho=160).imagem())))

    def test_linha_em_pe_nao_conta(self):
        m = self._mascara(Cena(brilho=160).linha(vertical(160), cor=56, espessura=20))
        self.assertIsNone(distancias.linha_atravessada(m))

    def test_com_a_linha_em_pe_junto_acha_a_atravessada(self):
        cena = Cena(brilho=160).linha(vertical(160), cor=56, espessura=20).linha([(0, 130), (320, 130)], cor=56)
        self.assertAlmostEqual(distancias.linha_atravessada(self._mascara(cena)), 130, delta=1.5)


class TestAjuste(unittest.TestCase):

    def test_recupera_o_chao_em_perspectiva(self):
        pontos = [(y, modelo_real(y)) for y in (90, 115, 140, 165)]
        m = distancias.ajustar(pontos, 180)
        self.assertLess(m.residuo_cm, 0.2)
        self.assertAlmostEqual(m.distancia(179.5), modelo_real(179.5), delta=0.3)   # extrapola a borda de baixo
        self.assertAlmostEqual(m.distancia(84), modelo_real(84), delta=0.3)

    def test_medidas_com_erro(self):
        rng = np.random.RandomState(1)
        pontos = [(y, modelo_real(y) + rng.normal(0, 0.3)) for y in (85, 100, 120, 140, 160, 175)]
        m = distancias.ajustar(pontos, 180)
        self.assertAlmostEqual(m.distancia(179.5), modelo_real(179.5), delta=0.8)

    def test_poucos_pontos(self):
        self.assertIsNone(distancias.ajustar([(100, 30.0)], 180))
        self.assertAlmostEqual(distancias.ajustar([(100, 30.0), (150, 20.0)], 180).distancia(125), 25.0)


class TestFaixasESugestoes(unittest.TestCase):

    def test_faixas_iguais_as_da_visao(self):
        f = distancias.faixas(180, 0.45, 4)
        self.assertEqual([x[:3] for x in f], [(0, 156, 180), (1, 132, 156), (2, 108, 132), (3, 84, 108)])

    def test_robo_centrado_no_box(self):
        # chassi v1 (28/11): 24,6 cm, 9,5 cm do eixo para tras, box 27: 1,2 cm de folga, eixo a 10,7 cm
        s = distancias.sugestoes(19.9, 26.0, 24.6, 9.5, 27.0)
        self.assertAlmostEqual(s["folga_cm"], 1.2)
        self.assertAlmostEqual(s["eixo_dentro_cm"], 10.7)
        self.assertAlmostEqual(s["avanco_cm"], 30.6)       # a conta da D-038
        self.assertAlmostEqual(s["box_cm"], 36.7)


class TestMedir(unittest.TestCase):

    def test_mede_pelos_quadros_e_ve_o_box(self):
        cena = (Cena(brilho=160).linha([(30, 150), (290, 150)], cor=56, espessura=14))

        class LeitorFalso(object):
            def quadros_novos(self, n):
                return [cena.imagem() for _ in range(n)]

        det = DetectorLinha(config(limiar_modo="local")["visao"], CALIBRACAO)
        y, box, img = calibrar_distancias.medir(LeitorFalso(), det)
        self.assertAlmostEqual(y, 150, delta=1.5)
        self.assertTrue(box)
        self.assertEqual(img.shape, (180, 320))


if __name__ == "__main__":
    unittest.main()
