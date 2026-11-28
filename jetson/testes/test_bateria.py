"""Bateria: porcentagem estimada e desligar a Jetson quando a ESP32 entra em FALHA_BATERIA."""
import unittest

from robocar import bateria, protocolo


def tel(vbat, estado=protocolo.PRONTO, flags=0):
    return {"vbat": vbat, "estado": estado, "flags": flags}


class TestPercentual(unittest.TestCase):

    def test_pontos_da_tabela(self):
        self.assertEqual(bateria.percentual_lipo(12.6), 100)
        self.assertEqual(bateria.percentual_lipo(11.4), 50)       # 3,8 V/celula
        self.assertEqual(bateria.percentual_lipo(9.9), 0)         # 3,3 V/celula
        self.assertEqual(bateria.percentual_lipo(13.0), 100)
        self.assertEqual(bateria.percentual_lipo(9.0), 0)

    def test_sem_bateria(self):
        self.assertIsNone(bateria.percentual_lipo(0.8))           # so USB (bancada)
        self.assertEqual(bateria.texto_bateria(tel(0.8)), "sem bateria (so USB)")

    def test_texto(self):
        self.assertEqual(bateria.texto_bateria(tel(11.4)), "11.40 V ~50%")
        self.assertIn("BAIXA", bateria.texto_bateria(tel(9.8, flags=protocolo.FLAG_BATERIA_BAIXA)))


class TestVigia(unittest.TestCase):

    def test_falha_por_tempo_desliga(self):
        v = bateria.VigiaBateria(30.0)
        self.assertIsNone(v.atualizar(0.0, tel(9.5, protocolo.FALHA_BATERIA)))
        self.assertIsNone(v.atualizar(29.0, tel(9.5, protocolo.FALHA_BATERIA)))
        self.assertEqual(v.atualizar(30.0, tel(9.5, protocolo.FALHA_BATERIA)), "desligar")

    def test_falha_que_some_recomeca_a_contagem(self):
        v = bateria.VigiaBateria(30.0)
        v.atualizar(0.0, tel(9.5, protocolo.FALHA_BATERIA))
        v.atualizar(20.0, tel(12.0))                              # ESP32 reiniciada / outra bateria
        self.assertIsNone(v.atualizar(40.0, tel(9.5, protocolo.FALHA_BATERIA)))

    def test_aviso_uma_vez_e_zero_desliga_nunca(self):
        v = bateria.VigiaBateria(0.0)
        self.assertEqual(v.atualizar(0.0, tel(9.8, flags=protocolo.FLAG_BATERIA_BAIXA)), "aviso")
        self.assertIsNone(v.atualizar(1.0, tel(9.8, flags=protocolo.FLAG_BATERIA_BAIXA)))
        self.assertIsNone(v.atualizar(999.0, tel(9.5, protocolo.FALHA_BATERIA)))
        self.assertIsNone(v.atualizar(1000.0, None))


if __name__ == "__main__":
    unittest.main()
