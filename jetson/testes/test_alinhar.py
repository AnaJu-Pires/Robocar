"""Alinhamento da camera torta (03/12/2026, D-054)."""
import os
import shutil
import tempfile
import unittest

import alinhar_camera
from robocar import configuracao
from robocar.visao import DetectorLinha
from testes.sintetico import CALIBRACAO, Cena, config


class TestAlinhar(unittest.TestCase):

    def test_mede_onde_a_linha_aparece_com_o_robo_reto(self):
        # camera virada: a linha sob o robo aparece inclinada para a direita
        quadros = [Cena(brilho=160, semente=k).linha([(176, 180), (190, 80)], cor=56, espessura=20).imagem()
                   for k in range(20)]
        cfg = config(limiar_modo="local")
        c = alinhar_camera.medir_centros(quadros, DetectorLinha(cfg["visao"], CALIBRACAO), 4)
        self.assertEqual(len(c), 4)
        self.assertGreater(c[3], c[0])
        self.assertAlmostEqual(c[0], 177.5 / 320, delta=0.01)
        # com o alinhamento, a mesma imagem da erro ~0 perto e longe
        r = DetectorLinha(cfg["visao"], CALIBRACAO, {"centro_faixas_frac": c}).processar(quadros[0])
        self.assertAlmostEqual(r["erro"], 0.0, delta=0.03)
        self.assertAlmostEqual(r["erro_longe"], 0.0, delta=0.03)

    def test_sem_linha_em_alguma_faixa(self):
        quadros = [Cena(brilho=160).linha([(160, 180), (160, 140)], cor=56, espessura=20).imagem()] * 5
        cfg = config(limiar_modo="local")
        self.assertIsNone(alinhar_camera.medir_centros(quadros, DetectorLinha(cfg["visao"], CALIBRACAO), 4))

    def test_salva_e_carrega(self):
        pasta = tempfile.mkdtemp()
        try:
            arq = os.path.join(pasta, "alinhamento.json")
            configuracao.salvar_alinhamento([0.5, 0.51, 0.52, 0.53], arq)
            self.assertEqual(configuracao.carregar_alinhamento(arq)["centro_faixas_frac"], [0.5, 0.51, 0.52, 0.53])
            self.assertIsNone(configuracao.carregar_alinhamento(os.path.join(pasta, "nao.json")))
        finally:
            shutil.rmtree(pasta)


if __name__ == "__main__":
    unittest.main()
