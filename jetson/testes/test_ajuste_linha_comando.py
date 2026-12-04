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


if __name__ == "__main__":
    unittest.main()
