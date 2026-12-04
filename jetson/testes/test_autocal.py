"""Calibracao com o robo parado esperando a largada (05/12/2026, D-062)."""
import unittest

from robocar.autocal import CalibradorParado
from robocar.visao import DetectorLinha
from testes.sintetico import CALIBRACAO, Cena, config, vertical


class TestCalibradorParado(unittest.TestCase):

    def test_calibra_com_linha_e_chao_e_ignora_imagem_sem_contraste(self):
        c = CalibradorParado(periodo_s=1.0, quadros=10)
        roi = Cena(brilho=200).linha(vertical(160), cor=50, espessura=24).imagem()[80:]
        res = None
        for k in range(12):
            res = c.atualizar(0.1 * k, roi) or res
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res[0], 200, delta=10)
        self.assertAlmostEqual(res[1], 50, delta=10)
        c2 = CalibradorParado(periodo_s=1.0, quadros=10)
        so_chao = Cena(brilho=200).imagem()[80:]
        self.assertTrue(all(c2.atualizar(0.1 * k, so_chao) is None for k in range(25)))

    def test_detector_usa_a_calibracao_nova(self):
        d = DetectorLinha(config(limiar_modo="adaptativo", linha_clara=True)["visao"], CALIBRACAO)
        razao = d.usar_calibracao(220.0, 40.0)
        self.assertAlmostEqual(razao, min(max(130 / 220.0, d.cfg["razao_min"]), d.cfg["razao_max"]))
        # linha branca em fundo preto com pouca luz (branco 150, preto 25): a calibracao parada acha a linha
        cena = Cena(brilho=25).linha(vertical(170), cor=150, espessura=20)
        d.usar_calibracao(255 - 25.0, 255 - 150.0)        # na imagem invertida, como a visao ve
        for _ in range(3):
            r = d.processar(cena.imagem())
        self.assertAlmostEqual(r["erro"], 10 / 160.0, delta=0.05)


if __name__ == "__main__":
    unittest.main()
