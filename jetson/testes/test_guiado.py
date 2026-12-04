"""make guiado: reconhecimento guiado comecando e terminando pelo botao de largada (05/12/2026).

O teste ponta a ponta (seguir_linha.py real com o firmware simulado, 3 apertos do botao) ficou fora da suite porque
precisa do g++; foi feito com o simulador de firmware/simulacao: so freio por 2-6 ms em cada aperto, nenhum PWM de andar.
"""
import sys
import unittest
from unittest import mock

import seguir_linha


class TestGuiado(unittest.TestCase):

    def _main(self, *args):
        with mock.patch.object(sys, "argv", ["seguir_linha.py"] + list(args)), mock.patch("builtins.print"):
            return seguir_linha.main()

    def test_sem_esp32_nao_roda(self):
        self.assertEqual(self._main("--guiado", "--sem-janela"), 2)

    def test_nao_combina_com_armar_gravar_ou_log(self):
        for extra in ("--armar", "--gravar", "--log"):
            self.assertEqual(self._main("--esp32", "/dev/nao_existe", "--guiado", extra), 2, extra)

    def test_iniciar_e_terminar(self):
        criados = []

        class Falso(object):
            def __init__(self, *a):
                criados.append(self)
                self.fechado = False

            def fechar(self):
                self.fechado = True

        with mock.patch.object(seguir_linha, "GravadorVideo", Falso), mock.patch.object(seguir_linha, "LogCSV", Falso), \
                mock.patch("builtins.print"):
            g, l = seguir_linha.iniciar_guiado({"camera": {"fps": 60}})
            self.assertEqual(len(criados), 2)
            self.assertEqual(seguir_linha.terminar_guiado(g, l), (None, None))
        self.assertTrue(all(c.fechado for c in criados))


if __name__ == "__main__":
    unittest.main()
