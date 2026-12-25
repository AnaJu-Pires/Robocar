"""D-108: testes controlados - sorteio, retomada e uma sessao inteira do seguir_linha com ESP32 e camera falsas."""

import collections
import contextlib
import csv
import glob
import io
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

import cv2

import seguir_linha
import situacao_teste
from robocar import configuracao, controle, experimento, protocolo
from testes.sintetico import Cena, vertical

DEF = {"semente": 7, "blocos": 2, "fim_cm": 60.0, "fim_s": 5.0, "cancelar_ate_cm": 20.0,
       "base": {"controle": {"v_reta": 0.9, "box_tempo_minimo_s": 999.0}},
       "condicoes": {"livre": {}, "global_45": {"controle": {"zona_lenta_v": 0.45, "zona_lenta_ate": 100000}},
                     "q30": {"experimento": {"cadencia_hz": 30.0}}}}


class Pasta(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.defs, self.res = os.path.join(self.tmp, "defs"), os.path.join(self.tmp, "res")
        os.makedirs(self.defs)
        self.definir(DEF)

    def definir(self, d, nome="t"):
        with open(os.path.join(self.defs, nome + ".json"), "w") as f:
            json.dump(d, f)

    def abrir(self, **kw):
        return experimento.Experimento("t", pasta=self.res, pasta_definicoes=self.defs, versao="abc", **kw)


class TestAgenda(Pasta):

    def test_cada_bateria_tem_cada_condicao_uma_vez(self):
        ag = experimento.sortear_agenda(list("abcdefg"), 12, 1)
        self.assertEqual(len(ag), 84)
        for b in range(1, 13):
            self.assertEqual(sorted(c for x, c in ag if x == b), list("abcdefg"))
        self.assertEqual(ag, experimento.sortear_agenda(list("gfedcba"), 12, 1))     # so depende da semente
        self.assertNotEqual(ag, experimento.sortear_agenda(list("abcdefg"), 12, 2))
        self.assertGreater(len({tuple(c for x, c in ag if x == b) for b in range(1, 13)}), 6)   # ordens diferentes

    def test_definicoes_do_repositorio(self):
        for arq in glob.glob(os.path.join(experimento.PASTA_DEFINICOES, "*.json")):
            nome = os.path.basename(arq)[:-5]
            e = experimento.Experimento(nome, pasta=self.res)
            self.assertEqual(len(e.agenda), e.d["blocos"] * len(e.d["condicoes"]))
            self.assertLess(e.d["cancelar_ate_cm"], e.d["fim_cm"])
            visoes = [json.dumps(c["visao"], sort_keys=True) for c in e.cfgs.values()]
            self.assertEqual(len(set(visoes)), 1)
        u = experimento.Experimento("u", pasta=self.res).cfgs
        self.assertEqual(u["local_45"]["controle"]["zona_lenta_v"], u["global_45"]["controle"]["zona_lenta_v"])
        dif = {k for k in u["local_45"]["controle"]
               if u["local_45"]["controle"][k] != u["global_45"]["controle"][k]}
        self.assertEqual(dif, {"zona_lenta_de", "zona_lenta_ate"})      # local e global: so muda onde o limite vale

    def test_posicao_so_muda_onde_a_freada_comeca(self):
        u = experimento.Experimento("u", pasta=self.res).cfgs["local_45"]
        p = experimento.Experimento("posicao", pasta=self.res).cfgs
        self.assertEqual(p["atraso_00"], u)                             # sem atraso = a condicao do teste u
        for nome, cfg in p.items():
            atraso = (cfg["controle"]["zona_lenta_de"] - u["controle"]["zona_lenta_de"]) / 1.165    # cm reais (D-110)
            self.assertAlmostEqual(atraso, float(nome[-2:]), delta=0.5)
            cfg["controle"]["zona_lenta_de"] = u["controle"]["zona_lenta_de"]
            self.assertEqual(cfg, u)

    def test_u2_repete_o_u_e_so_muda_o_sorteio(self):
        u, u2 = (experimento.Experimento(n, pasta=self.res) for n in ("u", "u2"))
        self.assertEqual(u2.cfgs, u.cfgs)
        for chave in ("blocos", "fim_cm", "fim_s", "cancelar_ate_cm"):
            self.assertEqual(u2.d[chave], u.d[chave])
        self.assertNotEqual(u2.d["semente"], u.d["semente"])
        self.assertNotEqual(u2.pasta, u.pasta)                          # os dados do u ficam intactos

    def test_busca_so_muda_quando_a_busca_inverte(self):
        b, u2 = (experimento.Experimento(n, pasta=self.res) for n in ("busca", "u2"))
        base = u2.cfgs["sem_limite"]
        self.assertEqual(b.cfgs["inverte_12"], base)                    # igual ao "sem limite" do u2
        self.assertEqual(base["controle"]["busca_inverter_s"], 1.2)
        self.assertEqual(b.cfgs["nao_inverte"], dict(base, controle=dict(base["controle"], busca_inverter_s=0.0)))

    def test_velocidade_usa_o_local_45_do_u2_e_avalia_as_3_ultimas(self):
        v, u2 = (experimento.Experimento(n, pasta=self.res) for n in ("velocidade", "u2"))
        self.assertEqual(v.cfgs, {"local_45": u2.cfgs["local_45"]})
        os.makedirs(os.path.join(v.pasta, "corridas"))

        def tela(e):
            s = io.StringIO()
            with contextlib.redirect_stdout(s):
                situacao_teste.velocidade(e)
            return s.getvalue()

        self.assertEqual(tela(v), "")
        for i, seg in enumerate((3.0, 1.8, 1.9, 2.5), 1):               # tempo de 25 a 211 cm
            v.largar(0.0)
            with open(os.path.join(v.pasta, "corridas", "L%03d.csv" % i), "w") as f:
                f.write("t,dist_pista\n5.0,\n6.0,10\n7.0,25\n%.2f,212\n9.9,300\n9.95" % (7.0 + seg))
            v.encerrar(5.0, "fim do trecho", 400.0)
            if i == 2:
                self.assertIn("Faltam 1", tela(v))
        self.assertIn("largada 4: 2.50 s", tela(v))
        self.assertIn("VELOCIDADE BOA: 1.90 s", tela(v))
        v.d["reta"].update(boa_ate_s=1.5, fraca_ate_s=1.6)
        self.assertIn("VELOCIDADE LENTA", tela(v))
        self.assertIsNone(experimento.tempo_no_trecho(os.path.join(v.pasta, "nao_existe.csv"), 25, 211))
        u2.d["reta"] = v.d["reta"]                                      # com mais de uma condicao nao mostra nada
        self.assertEqual(tela(u2), "")

    def test_condicao_nao_pode_mudar_visao_nem_parametro_lido_uma_vez(self):
        for ruim in ({"visao": {"inicio_roi": 0.3}}, {"controle": {"trim": 0.1}}):
            self.definir(dict(DEF, condicoes={"a": {}, "b": ruim}))
            self.assertRaises(experimento.ErroExperimento, self.abrir)

    def test_retoma_de_onde_parou_e_nao_repete_falha(self):
        e = self.abrir()
        p1 = e.proxima()
        e.largar(10.0)
        self.assertEqual(e.deve_parar(11.0, 59.0), None)
        self.assertEqual(e.deve_parar(11.0, 60.0), "fim do trecho")
        self.assertEqual(e.deve_parar(15.0, 5.0), "tempo")
        self.assertEqual(e.encerrar(12.0, "linha perdida", 45.0), experimento.FEITA)   # errar conta: nao repete
        e = self.abrir()                                    # religou
        p2 = e.proxima()
        self.assertEqual((p2["item"], p2["largada"]), (2, 2))
        self.assertEqual(e.agenda[0], (p1["bateria"], p1["condicao"]))

    def test_fim_do_trecho_nao_conta_a_procura_pela_linha(self):
        e = self.abrir()                                    # fim_cm 60
        e.largar(0.0)
        self.assertIsNone(e.deve_parar(0.5, 40.0))
        self.assertIsNone(e.deve_parar(1.0, 70.0, procurando=True))         # 30 cm de vaivem
        self.assertIsNone(e.deve_parar(1.1, 89.0))
        self.assertEqual(e.deve_parar(1.2, 90.0), "fim do trecho")
        e.encerrar(1.3, "fim do trecho", 91.0)
        self.assertEqual(e.eventos[-1]["procura_cm"], 30.0)
        e.largar(5.0)                                       # a proxima comeca do zero, e o desconto tem limite
        self.assertIsNone(e.deve_parar(5.1, 0.0, procurando=True))
        self.assertIsNone(e.deve_parar(6.0, 209.0, procurando=True))
        self.assertEqual(e.deve_parar(6.1, 210.0, procurando=True), "fim do trecho")

    def test_roda_travada_para_logo_e_repete_a_condicao(self):
        # piloto de 22/12: a roda direita parou de girar e o robo forcou 12 s no lugar (13 a 36 cm)
        e = self.abrir()                                    # cancelar_ate_cm 20
        e.largar(0.0)
        self.assertIsNone(e.deve_parar(3.9, 13.0))
        self.assertIsNone(e.deve_parar(4.1, 21.0))          # andou: segue ate o fim
        self.assertEqual(e.deve_parar(4.1, 13.0), experimento.TRAVADO)
        self.assertEqual(e.encerrar(4.2, experimento.TRAVADO, 13.0), experimento.INTERROMPIDA)
        self.assertEqual((e.proxima()["item"], e.proxima()["largada"]), (1, 2))

    def test_cancelada_e_queda_de_energia_repetem_a_condicao_mas_a_largada_segue_contando(self):
        e = self.abrir()
        e.largar(0.0)
        self.assertEqual(e.encerrar(0.3, "botao", 12.0, botao=True), experimento.CANCELADA)
        e.largar(5.0)                                       # e a energia cai: nao ha 'fim'
        with open(os.path.join(self.res, "t", "eventos.jsonl"), "a") as f:
            f.write('{"ev": "fim", "larg')                  # linha cortada
        e = self.abrir()
        self.assertEqual((e.proxima()["item"], e.proxima()["largada"]), (1, 3))
        e.largar(9.0)
        self.assertEqual(e.encerrar(11.0, "botao", 45.0, botao=True), experimento.FEITA)    # depois do limite: conta
        t = experimento.tabela_corridas(e.eventos)
        self.assertEqual([x["status"] for x in t], ["cancelada", "interrompida", "feita"])
        self.assertEqual(self.abrir().proxima()["item"], 2)

    def test_congela_na_primeira_largada(self):
        self.abrir()
        self.definir(dict(DEF, fim_cm=70.0))
        e = self.abrir()                                    # ninguem largou ainda: pode mudar
        e.largar(0.0)
        self.definir(dict(DEF, fim_cm=80.0))
        self.assertRaises(experimento.ErroExperimento, self.abrir)

    def test_tela_nao_conta_a_condicao(self):
        texto = self.abrir().andamento()
        self.assertIn("LARGADA 1 (bateria 1 de 2, corrida 1 de 3)", texto)
        self.assertFalse(any(c in texto for c in DEF["condicoes"]))


class TestCadenciador(unittest.TestCase):

    def test_segura_ate_o_ritmo_pedido(self):
        c, t, saidas = experimento.Cadenciador(40.0), 0.0, []
        for _ in range(50):
            t += 0.008                                      # visao de 8 ms
            t += c.espera(t)
            saidas.append(t)
        self.assertAlmostEqual((saidas[-1] - saidas[9]) / 40, 0.025, places=4)

    def test_atraso_grande_nao_acumula_e_zero_desliga(self):
        c = experimento.Cadenciador(40.0)
        c.espera(0.0)
        self.assertEqual(c.espera(1.0), 0.0)
        self.assertAlmostEqual(c.espera(1.008), 0.017)
        self.assertEqual(experimento.Cadenciador(0.0).espera(3.0), 0.0)


class Relogio(object):
    def __init__(self):
        self.t = 1000.0

    def time(self):
        return self.t

    def sleep(self, s):
        self.t += max(0.0, s)


class Esp32Falsa(object):
    """Firmware minimo: estados, $S, encoder da roda esquerda (a direita esta morta) e o botao pelo roteiro."""

    def __init__(self, relogio, roteiro):
        self.r, self.roteiro = relogio, list(roteiro)
        self.estado, self.enc, self.t_ant = protocolo.PRONTO, 0.0, relogio.t
        self.cmd, self.maior_parado = (0, 0), 0
        self.dist0 = 0.0
        self.historico = []
        self.muda = False           # cabo USB solto: nao chega mais nada

    def _andar(self):
        dt, self.t_ant = self.r.t - self.t_ant, self.r.t
        if self.estado == protocolo.ARMADO:
            self.enc += max(0, self.cmd[1]) / 1000.0 * 120.0 * 36.0 * dt    # trocar_motores: canal direito = esquerda
        if self.roteiro:
            cond, acao = self.roteiro[0]
            if cond(self):
                self.roteiro.pop(0)
                acao(self)

    def botao(self):
        if self.estado == protocolo.PRONTO:
            self.estado, self.dist0 = protocolo.ARMADO, self.enc
            self.historico.append("arma")
        elif self.estado == protocolo.ARMADO:
            self.estado = protocolo.PRONTO
            self.historico.append("botao para")

    def dist(self):
        return (self.enc - self.dist0) / 36.0

    @property
    def in_waiting(self):
        return 0 if self.muda else 1

    def read(self, n):
        self._andar()
        return protocolo.montar("T,%d,0,%d,11900,%d,0" % (int(self.r.t * 1000), int(self.enc), self.estado)).encode()

    def write(self, dados):
        for linha in dados.decode().split("\n"):
            corpo = protocolo.validar(linha) or ""
            if corpo.startswith("M,"):
                self.cmd = tuple(int(x) for x in corpo.split(",")[2:4])
                if self.estado != protocolo.ARMADO:
                    self.maior_parado = max(self.maior_parado, max(abs(x) for x in self.cmd))
            elif corpo == "S" and self.estado == protocolo.ARMADO:
                self.estado = protocolo.PRONTO
            elif corpo == "A":
                raise AssertionError("o teste controlado nunca arma sozinho")

    def close(self):
        pass


class CameraFalsa(object):
    eh_arquivo, descricao = False, "falsa"

    def __init__(self, relogio, fim, linha_a_partir=0.0):
        self.r, self.fim, self.t_linha = relogio, fim, 1000.0 + linha_a_partir
        self.img, self.sem = Cena().linha(vertical(160)).imagem(), Cena().imagem()

    def ler(self):
        self.r.t += 1 / 60.0
        if self.r.t >= self.fim:
            raise KeyboardInterrupt
        return True, self.img if self.r.t >= self.t_linha else self.sem

    def liberar(self):
        pass


class TestSessaoInteira(Pasta):

    def rodar(self, roteiro, dur=60.0, linha_a_partir=0.0):
        r = Relogio()
        esp = Esp32Falsa(r, roteiro)
        saida = io.StringIO()
        argv = ["x", "--esp32", "falsa", "--sem-janela", "--experimento", "t"]
        with mock.patch("time.time", r.time), mock.patch("time.sleep", r.sleep), \
                mock.patch("sys.argv", argv), mock.patch("signal.signal"), \
                mock.patch("robocar.esp32.abrir_porta", lambda *a: esp), \
                mock.patch("seguir_linha.Camera", lambda *a: CameraFalsa(r, 1000.0 + dur, linha_a_partir)), \
                mock.patch("seguir_linha.pode_desligar_sem_senha", lambda: True), \
                mock.patch.object(configuracao, "carregar_calibracao", lambda *a: None), \
                mock.patch.object(configuracao, "carregar_alinhamento", lambda *a: None), \
                mock.patch.object(experimento, "PASTA_DEFINICOES", self.defs), \
                mock.patch.object(experimento, "PASTA_RESULTADOS", self.res), contextlib.redirect_stdout(saida):
            codigo = seguir_linha.main()
        return codigo, esp, saida.getvalue()

    def eventos(self):
        with open(os.path.join(self.res, "t", "eventos.jsonl")) as f:
            return [json.loads(x) for x in f]

    def test_sem_botao_nao_anda(self):
        codigo, esp, tela = self.rodar([], dur=20.0)
        self.assertEqual((codigo, esp.maior_parado, esp.historico), (0, 0, []))
        self.assertIn("PODE TIRAR O CABO", tela)
        self.assertFalse(os.path.exists(os.path.join(self.res, "t", "eventos.jsonl")))

    def test_sessao_cancela_completa_e_nao_anda_depois_do_fim(self):
        def aperta(e):
            e.botao()

        def depois(s):
            """Aperta s segundos depois de ficar parado (reposicionar o robo)."""
            est = {"t": None}

            def cond(e):
                if e.estado != protocolo.PRONTO:
                    est["t"] = None
                    return False
                est["t"] = est["t"] or e.r.t
                return e.r.t - est["t"] >= s
            return cond
        roteiro = [(depois(4), aperta), (lambda e: e.dist() > 10, aperta)]       # 1a largada: cancelada a 10 cm
        roteiro += [(depois(4), aperta) for _ in range(7)]    # 6 corridas + 1 depois do fim
        codigo, esp, tela = self.rodar(roteiro, dur=80.0)
        self.assertEqual(codigo, 0)
        evs = self.eventos()
        fins = [e for e in evs if e["ev"] == "fim"]
        self.assertEqual([e["status"] for e in fins], ["cancelada"] + ["feita"] * 6)
        self.assertEqual([e["largada"] for e in fins], list(range(1, 8)))
        self.assertEqual([e["item"] for e in fins], [1, 1, 2, 3, 4, 5, 6])
        self.assertEqual({e["motivo"] for e in fins[1:]}, {"fim do trecho"})
        self.assertEqual(collections.Counter(e["condicao"] for e in fins[1:]), {"livre": 2, "global_45": 2, "q30": 2})
        self.assertIn("TESTE COMPLETO", tela)
        self.assertEqual(esp.historico.count("arma"), 8)
        self.assertEqual(esp.maior_parado, 0)
        self.assertLess(esp.dist(), 0.01)                   # a 8a largada nao andou
        for c in DEF["condicoes"]:
            self.assertNotIn(c, tela)

        por_cond = {}
        for e in fins[1:]:
            with open(os.path.join(self.res, "t", "corridas", "L%03d.csv" % e["largada"])) as f:
                todas = list(csv.DictReader(f))
            R = [x for x in todas if x["estado"] == controle.SEGUINDO]
            self.assertTrue(R)
            video = cv2.VideoCapture(os.path.join(self.res, "t", "corridas", "L%03d.avi" % e["largada"]))
            self.assertEqual(sum(1 for _ in iter(lambda: video.read()[0], False)), len(todas))   # 1 quadro = 1 linha
            por_cond[e["condicao"]] = R
        self.assertGreater(max(float(x["v"]) for x in por_cond["livre"]), 0.6)
        self.assertLessEqual(max(float(x["v"]) for x in por_cond["global_45"]), 0.4501)
        self.assertGreater(max(float(x["topo_livre"]) for x in por_cond["global_45"]), 0.6)
        dts = [float(b["t"]) - float(a["t"]) for a, b in zip(por_cond["q30"], por_cond["q30"][1:])]
        self.assertAlmostEqual(sum(dts) / len(dts), 1 / 30.0, delta=0.002)
        self.assertLess(float(por_cond["q30"][0]["fator_quadro"]), 0.6)     # ja largou com o ritmo medido
        for x in por_cond["livre"][5:50]:
            self.assertAlmostEqual(sum(float(x[k]) for k in ("u_p", "u_d", "u_i", "u_f")), float(x["u"]), delta=0.02)

    def test_longe_da_pista_libera_o_cabo_mas_o_botao_nao_faz_andar(self):
        def aperta(e):
            e.botao()
        # sem linha ate 10 s: aperta aos 6 s (nao larga), aos 10,1 s (linha a vista, mas sem calibrar ali) e aos 14 s
        roteiro = [(lambda e, x=x: e.r.t > 1000 + x, aperta) for x in (6, 10.1, 14)]
        _, esp, tela = self.rodar(roteiro, dur=20.0, linha_a_partir=10.0)
        self.assertLess(tela.index("PODE TIRAR O CABO"), tela.index("NAO LARGOU"))
        self.assertEqual(tela.count("NAO LARGOU"), 2)
        larg = [e for e in self.eventos() if e["ev"] == "largada"]
        self.assertEqual([e["largada"] for e in larg], [1])         # os apertos recusados nao contam
        self.assertGreater(larg[0]["t"], 1013.9)          # o terceiro aperto
        self.assertGreater(larg[0]["branco"] - larg[0]["preto"], 100)
        self.assertGreater(esp.dist(), 55)

    def test_queda_da_esp32_repete_a_corrida(self):
        def cai(e):
            e.estado = protocolo.FALHA_BATERIA
        self.rodar([(lambda e: e.r.t > 1006, lambda e: e.botao()), (lambda e: e.dist() > 30, cai)], dur=12.0)
        self.assertEqual([e.get("status") for e in self.eventos()], [None, "interrompida"])

    def test_esp32_muda_fecha_para_abrir_de_novo(self):
        def solta(e):
            e.muda = True
        codigo, _, tela = self.rodar([(lambda e: e.r.t > 1005, solta)], dur=30.0)
        self.assertEqual(codigo, 3)
        self.assertIn("a ESP32 parou de responder", tela)

    def test_argumentos_perigosos_recusados(self):
        base = ["--esp32", "x", "--sem-janela", "--experimento", "t"]
        for extra in (["--armar"], ["--ajuste", "controle.v_max=1"], ["--fotos", "1"]):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                seguir_linha.argumentos(base + extra)


if __name__ == "__main__":
    unittest.main()
