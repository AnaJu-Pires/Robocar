"""--ajuste SECAO.CHAVE=VALOR no make carro (pista oficial, 04/12/2026, D-064)."""
import unittest

import seguir_linha


class TestAjuste(unittest.TestCase):

    def _cfg(self, *ajustes):
        args = seguir_linha.argumentos(sum((["--ajuste", a] for a in ajustes), []))
        return seguir_linha.carregar(args)[0]

    def test_numero_texto_e_booleano(self):
        cfg = self._cfg("controle.v_max=0.55", "visao.limiar_modo=local", "controle.cruzamentos=true")
        self.assertEqual(cfg["controle"]["v_max"], 0.55)
        self.assertEqual(cfg["visao"]["limiar_modo"], "local")
        self.assertIs(cfg["controle"]["cruzamentos"], True)

    def test_chave_desconhecida_para_o_programa(self):
        with self.assertRaises(SystemExit):
            self._cfg("controle.vmax=0.5")

    def test_formato_errado_para_o_programa(self):
        with self.assertRaises(SystemExit):
            self._cfg("v_max=0.5")


class TestDuasTomadas(unittest.TestCase):
    """D-094 (05/12, competicao): sem poder mexer no codigo na hora, a 1a largada e o tudo ou nada (--tomada1) e
    a 2a, pelo botao, a segura (config normal)."""

    def _carregar(self, *argv):
        return seguir_linha.carregar(seguir_linha.argumentos(list(argv)))

    def test_tomada1_so_na_primeira_largada(self):
        cfg, _, cfg1 = self._carregar("--ajuste", "controle.v_max=0.6", "--tomada1", "controle.giro_max=0.75",
                                      "--tomada1", "controle.re_so_direita=true")
        self.assertEqual(cfg1["controle"]["giro_max"], 0.75)
        self.assertIs(cfg1["controle"]["re_so_direita"], True)
        self.assertEqual(cfg1["controle"]["v_max"], 0.6)              # --ajuste vale nas duas
        self.assertNotEqual(cfg["controle"]["giro_max"], 0.75)
        self.assertIs(seguir_linha.config_da_largada(cfg, cfg1, 1), cfg1)
        self.assertIs(seguir_linha.config_da_largada(cfg, cfg1, 2), cfg)
        self.assertIs(seguir_linha.config_da_largada(cfg, cfg1, 3), cfg)

    def test_sem_tomada1_sempre_o_config(self):
        cfg, _, cfg1 = self._carregar()
        self.assertIsNone(cfg1)
        self.assertIs(seguir_linha.config_da_largada(cfg, cfg1, 1), cfg)

    def test_tomada1_com_chave_errada_para_o_programa(self):
        with self.assertRaises(SystemExit):
            self._carregar("--tomada1", "controle.giromax=0.75")


    def test_uma_largada(self):
        args = seguir_linha.argumentos(["--uma-largada"])
        self.assertTrue(args.uma_largada)
        self.assertFalse(seguir_linha.argumentos([]).uma_largada)


if __name__ == "__main__":
    unittest.main()
