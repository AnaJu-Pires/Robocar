"""Linha do tempo das decisoes (04/12/2026, D-058)."""
import os
import shutil
import tempfile
import unittest

import linha_do_tempo
from robocar.registro import CAMPOS_LOG


def linha(t, estado, erro="", longe="", n=0, cz=0, box=0, esq=0.0, dist=0.0):
    d = dict.fromkeys(CAMPOS_LOG, "")
    d.update(t=t, estado=estado, erro=erro, erro_longe=longe, n_validos=n, cruzamento=cz, box=box, esq=esq,
             dist_cm=dist)
    return d


class TestLinhaDoTempo(unittest.TestCase):

    def test_conta_a_volta_e_avisa_quando_perto_e_longe_discordam(self):
        pasta = tempfile.mkdtemp()
        try:
            arq = os.path.join(pasta, "x.csv")
            seq = [linha(0, "AGUARDANDO"), linha(1, "SEGUINDO", 0.0, 0.0, 4), linha(2, "AVANCANDO", cz=1, dist=20),
                   linha(2.1, "SEGUINDO", 0.67, 0.04, 4, dist=22), linha(2.3, "BUSCANDO", esq=0.4, dist=25),
                   linha(2.4, "SEGUINDO", -0.05, -0.04, 4, dist=26), linha(5, "AVANCANDO", box=1, dist=100),
                   linha(6, "PARADO", dist=130), linha(6.5, "AGUARDANDO")]
            with open(arq, "w") as f:
                f.write(",".join(CAMPOS_LOG) + "\n")
                for d in seq:
                    f.write(",".join(str(d[c]) for c in CAMPOS_LOG) + "\n")
            saida = []
            linha_do_tempo.resumir(arq, saida.append, cruzamentos=True)
            texto = "\n".join(saida)
            self.assertIn("VOLTA 1", texto)
            self.assertIn("CRUZAMENTO", texto)
            self.assertIn("DISCORDAM", texto)
            self.assertIn("GIRA para a direita", texto)
            self.assertIn("PAROU NO BOX", texto)
            resumo = [l for l in saida if l.startswith("--- RESUMO")]
            self.assertEqual(len(resumo), 1)
            self.assertIn("5.0 s, 130 cm, velocidade media 26 cm/s", resumo[0])
            self.assertIn("perdeu a linha 1 vez(es) (0.1 s girando)", resumo[0])
            self.assertIn("terminou: PAROU NO BOX", resumo[0])
        finally:
            shutil.rmtree(pasta)

    def test_pista_sem_cruzamentos_nao_fala_em_cruzamento(self):
        ant = linha(1, "SEGUINDO", 0.2, 0.2, 1)
        self.assertNotIn("CRUZAMENTO", linha_do_tempo.explicar(ant, linha(2, "AVANCANDO", cz="1"), False).upper())
        self.assertIn("CRUZAMENTO", linha_do_tempo.explicar(ant, linha(2, "AVANCANDO", cz="1"), True))
        frase = linha_do_tempo.explicar(linha(2, "AVANCANDO"), linha(2.1, "BUSCANDO", esq=0.4), False)
        self.assertIn("viu a linha de um lado", frase)
        self.assertIn("direita", frase)

    def test_faixa_larga_sem_continuacao_nao_e_cruzamento(self):
        ant = linha(1, "SEGUINDO", 0.02, 0.02, 4)
        x = linha(2, "AVANCANDO", cz="1")
        self.assertNotIn("CRUZAMENTO", linha_do_tempo.explicar(ant, x, True, continuou=False))
        self.assertIn("CRUZAMENTO", linha_do_tempo.explicar(ant, x, True, continuou=True))

    def test_resumo_mostra_a_reta_confirmada(self):
        volta = [linha(0, "AGUARDANDO")]
        for k, (r, v) in enumerate((("0", 0.3), ("1", 0.7), ("1", 0.7), ("0", 0.4))):
            d = linha(1 + k, "SEGUINDO", 0.0, 0.0, 4, dist=10 * k)
            d.update(reta=r, v=v)
            volta.append(d)
        volta.append(linha(5, "AGUARDANDO", dist=40))
        r = linha_do_tempo.resumo_volta(volta)
        self.assertIn("reta confirmada 50 % do tempo seguindo (v max 0.70)", r)


if __name__ == "__main__":
    unittest.main()


class TestLadoDaBusca(unittest.TestCase):
    def test_busca_com_as_duas_rodas_para_frente(self):
        # D-076: 16:19, girando para a esquerda com E 0,16 / D 0,40 o resumo dizia "direita"
        ant = {"estado": "SEGUINDO", "t": "1.0", "esq": "0.15", "dir": "0.70", "erro": "-0.9", "erro_longe": "-1.0",
               "n_validos": "1", "cruzamento": "0", "box": "0", "dist_cm": "100"}
        x = dict(ant, estado="BUSCANDO", esq="0.16", dir="0.40", erro="", erro_longe="", n_validos="0")
        self.assertIn("GIRA para a esquerda", linha_do_tempo.explicar(ant, x))
        x = dict(x, esq="0.40", dir="0.16")
        self.assertIn("GIRA para a direita", linha_do_tempo.explicar(ant, x))


class TestLinhaVizinha(unittest.TestCase):
    def test_salto_explicado(self):
        ant = {"estado": "SEGUINDO", "t": "1.0", "esq": "0.70", "dir": "0.15", "erro": "0.83", "erro_longe": "0.66",
               "n_validos": "2", "cruzamento": "0", "box": "0", "dist_cm": "100"}
        x = dict(ant, estado="BUSCANDO", esq="0.40", dir="0.16", erro="-0.05", erro_longe="-0.15")
        self.assertIn("LINHA VIZINHA", linha_do_tempo.explicar(ant, x))
