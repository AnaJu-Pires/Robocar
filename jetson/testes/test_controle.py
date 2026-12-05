import unittest

from robocar import configuracao, controle
from testes.sintetico import ajustes_casa


def det(erro, erro_longe=None, marca=False, cruzamento=False, n_validos=4, box=False, box_centro=None):
    return {"erro": erro, "erro_longe": erro if erro_longe is None else erro_longe, "marca": marca,
            "cruzamento": cruzamento, "n_validos": n_validos if erro is not None else 0, "box": box,
            "box_centro": box_centro}


class TestControlador(unittest.TestCase):

    def setUp(self):
        cfg = configuracao.carregar_config(ajustes=ajustes_casa(parada={
            "usar_marca": True, "tempo_minimo_s": 1.0, "frames_confirmacao": 2, "atraso_s": 0.0}))
        self.cfg = cfg
        self.c = controle.Controlador(cfg["controle"], cfg["parada"])

    def test_parado_ate_iniciar(self):
        self.assertEqual(self.c.atualizar(det(0.3), 0.0)[:2], (0.0, 0.0))

    def test_linha_a_direita_acelera_roda_esquerda(self):
        self.c.iniciar(0.0)
        esq, dir_, _ = self.c.atualizar(det(0.3, 0.4), 0.02)
        self.assertGreater(esq, dir_)

    def test_comandos_limitados(self):
        self.c.iniciar(0.0)
        esq, dir_, _ = self.c.atualizar(det(1.0, 1.0), 0.02)
        self.assertLessEqual(max(abs(esq), abs(dir_)), 1.0)

    def _controle(self, **ajustes):
        cfg = configuracao.carregar_config(ajustes=ajustes_casa(controle=ajustes))
        return controle.Controlador(cfg["controle"], cfg["parada"])

    def test_freio_da_roda_de_dentro_tem_limite(self):
        # D-080: 16:05 de 04/12, 15,6 s parado com a roda de dentro freada (0) e a de fora a 0,67
        c = self._controle(roda_dentro_min=0.0, freio_dentro_max_s=0.6, roda_dentro_apos_freio=0.10, destravar_max=0.0)
        c.iniciar(0.0)
        t, dentro = 0.0, []
        for k in range(40):                     # 1,3 s de curva fechada a esquerda
            t = 0.5 + 0.033 * k
            esq, dir_, _ = c.atualizar(det(-0.1, -0.6), t)
            dentro.append((t, esq, dir_))
        self.assertTrue(all(e == 0.0 for tt, e, d in dentro if tt - 0.5 <= 0.55))    # freia na entrada
        self.assertTrue(all(e >= 0.10 - 1e-9 for tt, e, d in dentro if tt - 0.5 > 0.65))
        self.assertTrue(all(d > e for tt, e, d in dentro))                           # continua virando
        esq, dir_, _ = c.atualizar(det(0.0, 0.0), t + 0.033)                          # saiu da curva: zera a conta
        esq, dir_, _ = c.atualizar(det(-0.1, -0.6), t + 0.066)
        self.assertEqual(esq, 0.0)

    def test_roda_quase_parada_tambem_e_freio(self):
        # D-082 (17:39): a roda de dentro oscilava 0,000-0,012 e cada valor > 0 zerava a conta: 1,2 s travado
        c = self._controle(roda_dentro_min=0.0, freio_dentro_max_s=0.6, roda_dentro_apos_freio=0.10, destravar_max=0.0,
                           severidade_max=0.4)       # os valores de 17:39 (D-089/D-090 freiam menos)
        c.iniciar(0.0)
        for k in range(40):
            t = 0.5 + 0.033 * k
            ee = -0.1 if k % 2 else -0.08                   # erro de longe oscilando: roda de dentro 0 / ~0,01
            esq, dir_, _ = c.atualizar(det(0.03, -0.55 if k % 2 else -0.52), t)
        self.assertGreaterEqual(esq, 0.10 - 1e-9)

    def test_busca_nao_fica_girando_em_volta_da_roda_freada(self):
        c = self._controle(roda_dentro_min=0.0, busca_roda_dentro=0.0, freio_dentro_max_s=0.6,
                           roda_dentro_apos_freio=0.10, tempo_busca_s=3.0)
        c.iniciar(0.0)
        for k in range(5):
            c.atualizar(det(0.5, 0.7), 0.5 + 0.033 * k)
        esq, dir_, _ = c.atualizar(det(None), 0.70)
        self.assertEqual(c.estado, controle.BUSCANDO)
        self.assertEqual(dir_, 0.0)                         # gira para a direita: a direita e a de dentro, freada
        esq, dir_, _ = c.atualizar(det(None), 1.40)
        self.assertAlmostEqual(dir_, 0.10)
        self.assertGreater(esq, dir_)

    def test_freio_sem_limite_por_padrao(self):
        c = self._controle(roda_dentro_min=0.0)
        c.iniciar(0.0)
        for k in range(60):
            esq, dir_, _ = c.atualizar(det(-0.1, -0.6), 0.5 + 0.033 * k)
        self.assertEqual(esq, 0.0)

    def _perder_pela_borda(self, **ajustes):
        c = self._controle(**ajustes)
        c.iniciar(0.0)
        t = 0.5
        for e in (0.5, 0.65, 0.8, 0.85):                  # curva a direita: a linha vai para a borda e some
            c.atualizar(det(e, e, n_validos=2), t)
            t += 0.016
        c.atualizar(det(None), t)
        self.assertEqual(c.estado, controle.BUSCANDO)
        return c, t

    def _achou(self, c, t, e):
        for k in range(4):
            c.atualizar(det(e, e), t + 0.016 * (k + 1))
        return c.estado == controle.SEGUINDO

    def test_busca_depois_da_borda_nao_pega_o_trecho_do_meio(self):
        # D-081: 16:36 de 04/12, linha saiu pela direita (+0,83) e 0,05 s depois a busca seguiu o vizinho no meio
        c, t = self._perder_pela_borda()
        self.assertTrue(self._achou(c, t, -0.05))         # sem a regra: pega
        c, t = self._perder_pela_borda(busca_borda_s=0.4)
        self.assertFalse(self._achou(c, t, -0.05))
        self.assertTrue(self._achou(c, t + 0.1, 0.7))     # a de verdade volta pela borda do lado do giro
        c, t = self._perder_pela_borda(busca_borda_s=0.4)
        self.assertTrue(self._achou(c, t + 0.45, -0.05))  # passada a janela, vale a regra de antes

    def test_linha_de_perto_na_borda_manda_no_topo_do_u(self):
        # D-084 (17:55, fotos 0034-0037, 16,62 s): perto -0,47 (indo para a borda esquerda) e longe +0,30 (topo do U):
        # virava a direita e a linha saiu pela esquerda
        ganhos = {"kp": 0.25, "k_frente": 0.6}             # os da competicao (D-082)
        for ajuste, vira_esquerda in (({}, False), ({"frente_corta_de": 0.35, "frente_corta_ate": 0.6}, True)):
            c = self._controle(**ganhos, **ajuste)
            c.iniciar(0.0)
            for k in range(5):
                _, _, info = c.atualizar(det(-0.468, 0.30), 0.5 + 0.016 * k)
            self.assertEqual(info["u"] < 0, vira_esquerda, ajuste)
        c = self._controle(frente_corta_de=0.35, frente_corta_ate=0.6, **ganhos)
        c.iniciar(0.0)
        _, _, a = c.atualizar(det(-0.23, 0.56), 0.5)        # foto 0011: perto perto do meio, vale o longe
        c2 = self._controle(**ganhos)
        c2.iniciar(0.0)
        _, _, b = c2.atualizar(det(-0.23, 0.56), 0.5)
        self.assertAlmostEqual(a["u"], b["u"])
        self.assertGreater(a["u"], 0)

    def _perder_a_esquerda(self, **ajustes):
        c = self._controle(tempo_busca_s=3.0, busca_inverter_s=1.2, **ajustes)
        c.iniciar(0.0)
        t = 0.5
        for k in range(5):
            c.atualizar(det(-0.1, -0.48, n_validos=2), t)
            t += 0.016
        c.atualizar(det(None), t)
        self.assertEqual(c.estado, controle.BUSCANDO)
        self.assertLess(c.ultimo_lado, 0)
        return c, t

    def test_busca_aceita_linha_parada_numa_faixa_do_lado_do_giro(self):
        # D-084 (17:55, 23,4 s e 48,5 s): giro para a esquerda travado com a linha parada em -0,41 numa faixa so
        # por 0,9 s; a busca inverteu e pegou uma faixa na borda direita que nao era a pista
        c, t = self._perder_a_esquerda()
        for k in range(40):
            c.atualizar(det(-0.41, n_validos=1), t + 0.016 * (k + 1))
        self.assertEqual(c.estado, controle.BUSCANDO)       # sem a regra: continua buscando
        c, t = self._perder_a_esquerda(readquirir_uma_faixa_quadros=12)
        for k in range(11):
            c.atualizar(det(-0.41 + 0.005 * (k % 2), n_validos=1), t + 0.016 * (k + 1))
        self.assertEqual(c.estado, controle.BUSCANDO)
        c.atualizar(det(-0.41, n_validos=1), t + 0.016 * 12)
        self.assertEqual(c.estado, controle.SEGUINDO)

    def test_busca_nao_aceita_faixa_unica_pulando_nem_do_outro_lado(self):
        # 16:36: numa faixa so, alternava +0,45/+0,86 (dois trechos); do outro lado do giro tambem nao vale
        c, t = self._perder_a_esquerda(readquirir_uma_faixa_quadros=12)
        for k in range(30):
            c.atualizar(det(-0.45 if k % 2 else -0.86, n_validos=1), t + 0.016 * (k + 1))
        self.assertEqual(c.estado, controle.BUSCANDO)
        c, t = self._perder_a_esquerda(readquirir_uma_faixa_quadros=12)
        for k in range(30):
            c.atualizar(det(0.76, n_validos=1), t + 0.016 * (k + 1))
        self.assertEqual(c.estado, controle.BUSCANDO)

    def _travar(self, e, el, passo_e=0.0, **ajustes):
        """Virando com o encoder parado (dist fixa) por 3 s; devolve os comandos."""
        c = self._controle(roda_dentro_min=0.0, freio_dentro_max_s=0.6, roda_dentro_apos_freio=0.10, **ajustes)
        c.iniciar(0.0)
        cmds = []
        for k in range(180):
            t = 0.5 + k / 60.0
            esq, dir_, info = c.atualizar(det(e + passo_e * k, el + passo_e * k), t, 100.0)
            cmds.append((t, esq, dir_, info["destravar"]))
        return c, cmds

    def test_tranco_no_degrau(self):
        # D-085 (18:22, 5,3-10,1 s): parado num degrau mandando virar (E 0,10/D 0,70), forca extra no maximo, imagem parada
        c, cmds = self._travar(-0.75, -0.57)                 # desligado: desiste e fica parado
        self.assertFalse(any(d >= controle.TRANCO for _, _, _, d in cmds))
        c, cmds = self._travar(-0.75, -0.57, destravar_tranco_s=0.15)
        trancos = [(t, e, d) for t, e, d, b in cmds if b >= controle.TRANCO]
        self.assertTrue(trancos)
        self.assertTrue(all(e == 1.0 and d == 1.0 for _, e, d in trancos))
        self.assertFalse(c.destravar_desistiu)               # nao desiste enquanto a imagem prova que travou
        self.assertGreater(cmds[-1][0] - trancos[0][0], 1.0)  # continua dando trancos ate o fim

    def test_sem_tranco_com_imagem_mexendo_ou_reta(self):
        c, cmds = self._travar(-0.75, -0.57, passo_e=0.004, destravar_tranco_s=0.15)   # girando: a linha anda
        self.assertFalse(any(b >= controle.TRANCO for _, _, _, b in cmds))
        c, cmds = self._travar(0.0, 0.0, destravar_tranco_s=0.15)   # reta: imagem igual andando ou parado (encoder?)
        self.assertFalse(any(b >= controle.TRANCO for _, _, _, b in cmds))

    def test_roda_de_dentro_nunca_da_re_seguindo(self):
        # 28/11: com erro grande a correcao passava de v e uma roda dava re: o robo girava no proprio eixo
        self.c.iniciar(0.0)
        for k, e in enumerate((-1.0, -0.98, 0.9, 1.0, -0.5)):
            esq, dir_, info = self.c.atualizar(det(e, e), 1.0 + 0.02 * k)
            self.assertGreaterEqual(min(esq, dir_), -1e-9, "erro %.2f: E=%.2f D=%.2f" % (e, esq, dir_))

    def test_forca_para_virar_mesmo_devagar(self):
        # 29/11: freando para a curva (v_min), a correcao ficava limitada a 0,7 x v (0,07) e o robo saia da
        # linha. Agora a diferenca entre as rodas e 2u e a roda de dentro fica no minimo, sem freio nem re
        self.c.iniciar(0.0)
        for k in range(5):
            esq, dir_, info = self.c.atualizar(det(-0.6, -0.8), 1.0 + 0.02 * k)
        self.assertLess(info["u"], -0.2)
        self.assertAlmostEqual(dir_ - esq, -2 * info["u"], places=6)
        self.assertAlmostEqual(esq, self.cfg["controle"]["roda_dentro_min"], places=6)
        self.assertGreater(dir_, 0.4)

    def test_fim_de_curva_fechada_nao_vira_cruzamento(self):
        # 03/12: o longe vinha em -0,7; no ultimo quadro, 1 faixa so e -0,43 -> seguiu reto e saiu da pista
        self.c.iniciar(0.0)
        for k in range(8):
            self.c.atualizar(det(-0.3, -0.7, n_validos=2), 1.0 + 0.03 * k)
        self.c.atualizar(det(-0.43, -0.43, n_validos=1), 1.3)
        self.c.atualizar(det(None, cruzamento=True), 1.33)
        self.assertEqual(self.c.estado, controle.BUSCANDO)
        self.assertLess(self.c.ultimo_lado, 0)

    def test_pista_sem_cruzamentos_nunca_segue_reto_por_cruzamento(self):
        # 05/12: na pista da competicao nao ha cruzamentos; linha deitada numa curva nao e "seguir reto"
        cfg = dict(self.cfg["controle"], cruzamentos=False)
        c = controle.Controlador(cfg, self.cfg["parada"])
        c.iniciar(0.0)
        for k in range(8):
            c.atualizar(det(0.3, 0.45), 1.0 + 0.03 * k)
        c.atualizar(det(None, cruzamento=True), 1.3)
        self.assertEqual(c.estado, controle.BUSCANDO)
        c2 = controle.Controlador(cfg, self.cfg["parada"])        # indo reto de verdade: fim da linha continua valendo
        c2.iniciar(0.0)
        c2.atualizar(det(0.02, 0.03), 1.0)
        c2.atualizar(det(None, cruzamento=True), 1.03)
        self.assertEqual(c2.estado, controle.AVANCANDO)

    def test_marca_antes_da_curva_nao_faz_seguir_reto(self):
        # 29/11: a marca "|" logo antes da curva virou "cruzamento" e o robo seguiu reto para fora da pista
        self.c.iniciar(0.0)
        self.c.atualizar(det(-0.27, -0.72), 1.0)
        self.c.atualizar(det(None, cruzamento=True), 1.02)
        self.assertEqual(self.c.estado, controle.BUSCANDO)
        self.assertLess(self.c.ultimo_lado, 0)

    def test_roda_de_dentro_nunca_zera_seguindo(self):
        # 28/11: a roda de dentro chegava a 0 = freio na ESP32 armada; o robo girava com ela travada
        self.c.iniciar(0.0)
        for k, e in enumerate((-1.0, 1.0, 0.6, -0.4)):
            esq, dir_, info = self.c.atualizar(det(e, e), 1.0 + 0.02 * k)
            self.assertGreater(min(esq, dir_), 0.0, "erro %.2f: E=%.3f D=%.3f" % (e, esq, dir_))

    def test_integral_compensa_desvio_constante(self):
        cfg = dict(self.cfg["controle"], kp=0.0, kd=0.0, k_frente=0.0)
        c = controle.Controlador(cfg, self.cfg["parada"])
        c.iniciar(0.0)
        u = [c.atualizar(det(0.2, 0.2), 1.0 + 0.02 * k)[2]["u"] for k in range(200)]
        self.assertGreater(u[-1], u[5])                                 # cresce com o erro parado
        self.assertLessEqual(u[-1], cfg["ki"] * cfg["i_max"] + 1e-9)     # e tem limite

    def test_reduz_velocidade_em_curva(self):
        self.c.iniciar(0.0)
        _, _, reta = self.c.atualizar(det(0.0, 0.0), 1.0)     # depois da rampa de largada
        _, _, curva = self.c.atualizar(det(0.0, 0.6), 1.02)
        self.assertLess(curva["v"], reta["v"])

    def test_acelera_aos_poucos_e_freia_na_hora(self):
        a = self.cfg["controle"]["acel_max"]
        self.c.iniciar(0.0)
        _, _, i1 = self.c.atualizar(det(0.0, 0.0), 0.05)
        self.assertAlmostEqual(i1["v"], min(self.cfg["controle"]["v_max"], a * 0.05), places=6)
        _, _, i2 = self.c.atualizar(det(0.0, 0.0), 2.0)
        self.assertAlmostEqual(i2["v"], self.cfg["controle"]["v_max"], places=6)
        _, _, i3 = self.c.atualizar(det(0.0, 0.9), 2.02)          # curva: cai direto para v_min
        self.assertAlmostEqual(i3["v"], self.cfg["controle"]["v_min"], places=6)

    def test_sem_limite_de_aceleracao(self):
        self.cfg["controle"]["acel_max"] = 0.0
        self.c = controle.Controlador(self.cfg["controle"], self.cfg["parada"])
        self.c.iniciar(0.0)
        _, _, i = self.c.atualizar(det(0.0, 0.0), 0.02)
        self.assertAlmostEqual(i["v"], self.cfg["controle"]["v_max"], places=6)

    def test_linha_perdida_busca_e_depois_para(self):
        self.c.iniciar(0.0)
        self.c.atualizar(det(0.3), 0.02)
        esq, dir_, _ = self.c.atualizar(det(None), 0.05)
        self.assertEqual(self.c.estado, controle.BUSCANDO)
        self.assertTrue(esq > 0 > dir_, "deve girar para o ultimo lado visto (direita)")
        self.c.atualizar(det(None), 0.05 + self.cfg["controle"]["tempo_busca_s"] + 0.01)
        self.assertEqual(self.c.estado, controle.PARADO)

    def test_fim_da_linha_indo_reto_segue_reto_e_para(self):
        # box: a camera perde o fim da linha antes de as rodas chegarem nele -> segue reto e para
        avanco = self.cfg["controle"]["avanco_s"]
        self.c.iniciar(0.0)
        self.c.atualizar(det(0.05, 0.1), 1.0)
        esq, dir_, info = self.c.atualizar(det(None), 1.02)
        self.assertEqual(self.c.estado, controle.AVANCANDO)
        self.assertEqual(esq, dir_, "sem linha indo reto: as duas rodas iguais (reto, sem girar)")
        self.assertGreater(esq, 0.0)
        self.assertLessEqual(esq, self.cfg["controle"]["v_avanco"])
        self.c.atualizar(det(None), 1.02 + avanco - 0.01)
        self.assertEqual(self.c.estado, controle.AVANCANDO)
        self.assertEqual(self.c.atualizar(det(None), 1.02 + avanco + 0.01)[:2], (0.0, 0.0))
        self.assertEqual(self.c.estado, controle.PARADO)
        self.assertEqual(self.c.motivo, "fim da linha")

    def test_linha_volta_depois_do_buraco_continua_seguindo(self):
        # cruzamento/falha curta na linha reta: segue reto e retoma quando a linha reaparece
        self.c.iniciar(0.0)
        self.c.atualizar(det(0.0), 1.0)
        self.c.atualizar(det(None), 1.02)
        self.c.atualizar(det(None), 1.10)
        self.assertEqual(self.c.estado, controle.AVANCANDO)
        self.c.atualizar(det(0.02), 1.12)
        self.assertEqual(self.c.estado, controle.AVANCANDO, "1 quadro so ainda nao confirma a linha")
        self.c.atualizar(det(0.02), 1.14)
        self.assertEqual(self.c.estado, controle.SEGUINDO)

    def test_linha_perdida_so_volta_com_linha_confirmada(self):
        # 28/11: girando atras da linha, um pedaco de sombra/canto numa faixa so virava "a linha"
        self.c.iniciar(0.0)
        self.c.atualizar(det(0.3), 0.02)
        self.c.atualizar(det(None), 0.05)
        self.assertEqual(self.c.estado, controle.BUSCANDO)
        for i in range(5):                                    # uma faixa so: nao conta
            self.c.atualizar(det(-0.99, n_validos=1), 0.07 + 0.02 * i)
            self.assertEqual(self.c.estado, controle.BUSCANDO)
        self.c.atualizar(det(0.2, n_validos=3), 0.20)         # 1 quadro bom
        self.assertEqual(self.c.estado, controle.BUSCANDO)
        self.c.atualizar(det(None), 0.22)                     # sumiu de novo: zera a contagem
        self.c.atualizar(det(0.2, n_validos=3), 0.24)
        self.assertEqual(self.c.estado, controle.BUSCANDO)
        self.c.atualizar(det(0.2, n_validos=3), 0.26)         # 2 quadros seguidos: volta a seguir
        self.assertEqual(self.c.estado, controle.SEGUINDO)

    def test_girando_para_a_direita_nao_pega_linha_que_aparece_a_esquerda(self):
        # 03/12: girava para a direita atras da linha e pegou outro trecho da pista a esquerda (cortou caminho)
        self.c.iniciar(0.0)
        self.c.atualizar(det(0.8), 0.02)
        self.c.atualizar(det(None), 0.05)
        self.assertEqual(self.c.estado, controle.BUSCANDO)
        for k in range(4):
            self.c.atualizar(det(-0.74, -0.43, n_validos=2), 0.07 + 0.02 * k)
            self.assertEqual(self.c.estado, controle.BUSCANDO)
        for k in range(2):                                     # a da direita (ou perto do centro) vale
            self.c.atualizar(det(0.6, 0.8, n_validos=3), 0.2 + 0.02 * k)
        self.assertEqual(self.c.estado, controle.SEGUINDO)

    def test_depois_do_cruzamento_so_vale_linha_a_frente(self):
        self.c.iniciar(0.0)
        self.c.atualizar(det(0.0), 1.0)
        self.c.atualizar(det(None, cruzamento=True), 1.02)
        self.assertEqual(self.c.estado, controle.AVANCANDO)
        for k in range(4):                                     # outro trecho, longe dos dois lados: nao
            self.c.atualizar(det(0.73, 0.93, n_validos=3), 1.04 + 0.02 * k)
            self.assertEqual(self.c.estado, controle.AVANCANDO)
        for k in range(2):                                     # braco do X embaixo, continuacao a frente: sim
            self.c.atualizar(det(0.73, 0.0, n_validos=4), 1.2 + 0.02 * k)
        self.assertEqual(self.c.estado, controle.SEGUINDO)

    def test_seguindo_uma_faixa_basta(self):
        # ja seguindo (linha rastreada), uma faixa so continua valendo (curva fechada, linha na borda)
        self.c.iniciar(0.0)
        self.c.atualizar(det(0.1), 0.02)
        self.c.atualizar(det(0.6, n_validos=1), 0.04)
        self.assertEqual(self.c.estado, controle.SEGUINDO)

    def test_cruzamento_sem_faixa_valida_segue_reto_mesmo_com_erro(self):
        self.c.iniciar(0.0)
        self.c.atualizar(det(0.4), 1.0)                     # vinha corrigindo para a direita
        esq, dir_, _ = self.c.atualizar(det(None, cruzamento=True), 1.02)
        self.assertEqual(self.c.estado, controle.AVANCANDO)
        self.assertEqual(esq, dir_)

    def test_avanco_desligado_volta_a_girar(self):
        self.cfg["controle"]["avanco_s"] = 0.0
        self.c = controle.Controlador(self.cfg["controle"], self.cfg["parada"])
        self.c.iniciar(0.0)
        self.c.atualizar(det(0.0), 1.0)
        self.c.atualizar(det(None), 1.02)
        self.assertEqual(self.c.estado, controle.BUSCANDO)

    def test_marca_ignorada_antes_do_tempo_minimo(self):
        self.c.iniciar(0.0)
        self.c.atualizar(det(0.0, marca=True), 0.5)
        self.c.atualizar(det(0.0, marca=True), 0.6)
        self.assertEqual(self.c.estado, controle.SEGUINDO)

    def test_marca_confirmada_para_no_box(self):
        self.c.iniciar(0.0)
        self.c.atualizar(det(0.0, marca=True), 1.1)
        self.c.atualizar(det(0.0, marca=True), 1.2)
        self.assertEqual(self.c.estado, controle.PARADO)


class TestPistaSemCruzamentos(unittest.TestCase):
    """05/12, pista oficial: saindo de uma curva fechada para a direita ele seguiu reto 8 s vendo a pista a
    direita (log 20261204_124248, 66,2 s)."""

    def _ctl(self, cruzamentos):
        cfg = configuracao.carregar_config(ajustes=ajustes_casa(controle={"cruzamentos": cruzamentos}))
        c = controle.Controlador(cfg["controle"], cfg["parada"])
        c.iniciar(0.0)
        return c

    def _sai_da_curva(self, c):
        # a linha vem da direita e vai sumindo: o longe cai junto com o perto quando so resta 1 faixa
        seq = [(0.27, 0.62, 2), (0.26, 0.61, 2), (0.23, 0.61, 2), (0.22, 0.22, 1), (0.19, 0.19, 1),
               (0.17, 0.17, 1), (0.18, 0.18, 1), (0.21, 0.21, 1)]
        for k, (e, l, n) in enumerate(seq):
            c.atualizar(det(e, l, n_validos=n), 1.0 + 0.017 * k)
        c.atualizar(det(None, cruzamento=True), 1.2)

    def test_ponta_da_curva_nao_e_reta(self):
        c = self._ctl(False)
        self._sai_da_curva(c)
        self.assertEqual(c.estado, controle.BUSCANDO)
        self.assertGreater(c.ultimo_lado, 0)

    def test_reta_de_verdade_continua_reta(self):
        c = self._ctl(False)
        for k in range(10):
            c.atualizar(det(0.05, 0.02), 1.0 + 0.017 * k)
        c.atualizar(det(None), 1.2)
        self.assertEqual(c.estado, controle.AVANCANDO)

    def _avancando_e_ve_a_direita(self, c):
        for k in range(10):
            c.atualizar(det(0.05, 0.02), 1.0 + 0.017 * k)
        c.atualizar(det(None), 1.2)
        self.assertEqual(c.estado, controle.AVANCANDO)
        for k in range(3):
            c.atualizar(det(0.64, 0.64, n_validos=1), 1.25 + 0.017 * k)

    def test_seguindo_reto_ve_a_linha_ao_lado_e_gira(self):
        c = self._ctl(False)
        self._avancando_e_ve_a_direita(c)
        self.assertEqual(c.estado, controle.BUSCANDO)
        self.assertGreater(c.ultimo_lado, 0)
        esq, dir_, _ = c.atualizar(det(None), 1.4)
        self.assertGreater(esq, 0)
        self.assertLessEqual(dir_, 0)

    def test_com_cruzamentos_braco_ao_lado_e_ignorado(self):
        c = self._ctl(True)
        self._avancando_e_ve_a_direita(c)
        self.assertEqual(c.estado, controle.AVANCANDO)


class TestPistaOficial(unittest.TestCase):
    """05/12, pista oficial (log 20261204_130240), com o config.json da competicao."""

    def setUp(self):
        self.cfg = configuracao.carregar_config()
        self.c = controle.Controlador(self.cfg["controle"], self.cfg["parada"])
        self.c.iniciar(0.0)

    def test_curva_fechada_nao_acelera_a_roda_de_fora(self):
        # roda de fora chegava a 0,86 (reta: 0,49)
        for k in range(10):
            esq, dir_, _ = self.c.atualizar(det(-0.9, -1.0), 1.0 + 0.017 * k)
        self.assertLessEqual(dir_, self.cfg["controle"]["roda_fora_max"] + 1e-9)
        self.assertLess(dir_, self.cfg["controle"]["v_max"] + 0.25)
        self.assertGreater(dir_ - esq, 0.3, "ainda vira forte")
        reta = [self.c.atualizar(det(0.0, 0.0), 3.0 + 0.017 * k)[:2] for k in range(60)][-1]
        self.assertGreater((reta[0] + reta[1]) / 2, (esq + dir_) / 2, "a reta e mais rapida que a curva")

    def test_comeca_a_virar_quando_o_longe_ve_a_curva(self):
        # 05/12: perto ainda no meio, longe ja em -0,4 (o grampo aparecendo): antes E 0,32 / D 0,50
        for k in range(3):
            esq, dir_, _ = self.c.atualizar(det(-0.06, -0.4), 1.0 + 0.017 * k)
        self.assertGreater(dir_ - esq, 0.35)

    def test_reta_nao_vira(self):
        for k in range(30):
            esq, dir_, _ = self.c.atualizar(det(0.0, 0.0), 1.0 + 0.017 * k)
        self.assertAlmostEqual(esq, dir_, delta=0.02)

    def test_busca_gira_em_volta_da_roda_de_dentro(self):
        # a roda esquerda nao dava re: o giro para a esquerda nao girava
        for k in range(5):
            self.c.atualizar(det(-0.6, -0.8), 1.0 + 0.017 * k)
        esq, dir_, _ = self.c.atualizar(det(None), 1.2)
        self.assertEqual(self.c.estado, controle.BUSCANDO)
        self.assertEqual(esq, 0.0)
        self.assertGreater(dir_, 0.3)

    def test_pivo_da_busca_nao_aciona_o_destravar(self):
        for k in range(5):
            self.c.atualizar(det(-0.6, -0.8), 1.0 + 0.017 * k, 100.0)
        for k in range(40):
            esq, dir_, info = self.c.atualizar(det(None), 1.2 + 0.02 * k, 100.0)   # encoder (roda freada) parado
        self.assertEqual(info["destravar"], 0.0)
        self.assertLessEqual(dir_, self.cfg["controle"]["busca_v_max"] + 1e-9)   # so a rampa da busca (D-070)

    def test_box_falso_logo_depois_da_busca_com_a_linha_na_borda(self):
        for k in range(150):
            self.c.atualizar(det(-0.6, -0.9), 1.0 + 0.017 * k)  # grampo para a esquerda
        self.c.atualizar(det(None), 3.6)                       # perde e busca
        self.assertEqual(self.c.estado, controle.BUSCANDO)
        for k in range(6):
            self.c.atualizar(det(-0.97, -1.0, box=True, box_centro=-0.26), 3.65 + 0.017 * k)
        self.assertFalse(self.c.no_box)
        self.assertEqual(self.c.estado, controle.SEGUINDO)

    def test_box_de_verdade_ainda_conta(self):
        for k in range(150):
            self.c.atualizar(det(0.0), 1.0 + 0.017 * k)
        for k in range(2):
            self.c.atualizar(det(-0.24, -0.26, box=True, box_centro=-0.23), 3.6 + 0.017 * k)
        self.assertTrue(self.c.no_box)

    def _ate_buscar(self):
        for k in range(150):
            self.c.atualizar(det(-0.6, -0.9), 1.0 + 0.017 * k)      # grampo para a esquerda
        self.c.atualizar(det(None), 3.6)
        self.assertEqual(self.c.estado, controle.BUSCANDO)

    def test_box_preenchido_visto_no_giro_de_busca(self):
        # fotos 0172-0176: perdeu a linha no grampo antes do box e, girando, o box branco encheu a imagem
        self._ate_buscar()
        cheio = dict(det(None, cruzamento=True), box_cheio=True, box_centro=-0.2)
        for k in range(3):
            esq, dir_, _ = self.c.atualizar(cheio, 3.65 + 0.017 * k)
        self.assertTrue(self.c.no_box)
        self.assertTrue(self.c.box_pelo_cheio)
        self.assertEqual(self.c.estado, controle.AVANCANDO)
        self.assertLess(esq, dir_, "corrige para o meio da mancha (a esquerda)")

    def test_box_preenchido_precisa_de_quadros_seguidos(self):
        self._ate_buscar()
        cheio = dict(det(None, cruzamento=True), box_cheio=True, box_centro=-0.2)
        self.c.atualizar(cheio, 3.65)
        self.c.atualizar(det(None), 3.67)
        self.c.atualizar(cheio, 3.69)
        self.assertFalse(self.c.no_box)

    def test_mancha_com_linha_a_vista_nao_e_box(self):
        for k in range(150):
            self.c.atualizar(det(0.0), 1.0 + 0.017 * k)
        for k in range(5):
            self.c.atualizar(dict(det(-0.6, -0.6, n_validos=1), box_cheio=True, box_centro=-0.2), 3.6 + 0.017 * k)
        self.assertFalse(self.c.no_box)

    def test_box_preenchido_para_depois_de_box_cheio_cm(self):
        self._ate_buscar()
        cheio = dict(det(None, cruzamento=True), box_cheio=True, box_centro=0.0)
        d = 300.0
        for k in range(200):
            self.c.atualizar(cheio, 3.65 + 0.017 * k, d)
            d += 0.5
            if self.c.estado == controle.PARADO:
                break
        self.assertEqual(self.c.estado, controle.PARADO)
        self.assertAlmostEqual(d - 300.0, self.cfg["controle"]["box_cheio_cm"], delta=2.0)

    def test_seguir_reto_depois_da_busca_nao_se_arrasta(self):
        # v_ant ~0,09 depois da busca: ficava 8 s a 0,09
        self.c.v_ant = 0.09
        self.c.estado = controle.SEGUINDO
        esq, dir_, info = self.c._avancar(5.0, {})
        self.assertGreaterEqual(info["v"], min(self.cfg["controle"]["v_min"], self.cfg["controle"]["v_avanco"]))


class TestBox(unittest.TestCase):
    """29/11/2026: dentro do box o contorno virava "linha"; o robo seguia a lateral e batia na parede."""

    def setUp(self):
        self.cfg = configuracao.carregar_config(ajustes=ajustes_casa())
        self.c = controle.Controlador(self.cfg["controle"], self.cfg["parada"])
        self.c.iniciar(0.0)

    def test_entrada_do_box_segue_reto_sem_olhar_a_linha_e_para_pela_distancia(self):
        avanco = self.cfg["controle"]["box_cm"]
        self.c.atualizar(det(0.0), 3.0, 200.0)
        self.c.atualizar(det(None, cruzamento=True, box=True), 3.02, 201.0)
        self.c.atualizar(det(None, cruzamento=True, box=True), 3.04, 202.0)   # 2 quadros: entrou
        self.assertEqual(self.c.estado, controle.AVANCANDO)
        esq, dir_, _ = self.c.atualizar(det(0.7), 3.10, 205.0)              # lateral do box: ignorada
        self.assertEqual(self.c.estado, controle.AVANCANDO)
        self.assertEqual(esq, dir_)
        self.c.atualizar(det(0.7), 4.0, 202.0 + avanco - 0.5)
        self.assertEqual(self.c.estado, controle.AVANCANDO)
        self.c.atualizar(det(0.7), 4.1, 202.0 + avanco + 0.5)
        self.assertEqual(self.c.estado, controle.PARADO)
        self.assertEqual(self.c.motivo, "box")

    def test_box_falso_volta_a_seguir_se_a_linha_continua_no_centro(self):
        # 30/11: dois "boxes" no meio da pista; depois deles a linha continuou no centro por centenas de quadros
        self.c.atualizar(det(0.0), 3.0, 100.0)
        self.c.atualizar(det(None, cruzamento=True, box=True), 3.02, 101.0)
        self.c.atualizar(det(None, cruzamento=True, box=True), 3.04, 102.0)
        self.assertTrue(self.c.no_box)
        self.c.atualizar(det(0.1, n_validos=1), 3.06, 103.0)               # trecho antes da borda: nao conta
        self.c.atualizar(det(0.8, n_validos=4), 3.08, 104.0)               # lateral do box: nao conta
        for k in range(2):
            self.c.atualizar(det(0.1, n_validos=4), 3.10 + 0.02 * k, 105.0 + k)
            self.assertEqual(self.c.estado, controle.AVANCANDO)
        self.c.atualizar(det(0.1, n_validos=4), 3.14, 107.0)
        self.assertEqual(self.c.estado, controle.SEGUINDO)
        self.assertFalse(self.c.no_box)
        self.assertEqual(self.c.box_cancelados, 1)

    def test_dentro_do_box_centraliza_pelas_laterais(self):
        # 03/12: parou torto, com a roda direita em cima da lateral
        self.c.atualizar(det(0.0), 3.0, 100.0)
        self.c.atualizar(det(None, cruzamento=True, box=True), 3.02, 101.0)
        self.c.atualizar(det(None, cruzamento=True, box=True), 3.04, 102.0)
        esq, dir_, _ = self.c.atualizar(det(None, box_centro=-0.2), 3.06, 103.0)   # meio do box a esquerda
        self.assertEqual(self.c.estado, controle.AVANCANDO)
        self.assertLess(esq, dir_)
        self.assertLessEqual(dir_ - esq, 2 * self.cfg["controle"]["box_giro_max"] + 1e-9)
        esq, dir_, _ = self.c.atualizar(det(None), 3.08, 104.0)                    # sem laterais: reto
        self.assertEqual(esq, dir_)

    def test_box_logo_apos_a_largada_nao_conta(self):
        for k in range(5):
            self.c.atualizar(det(0.0, box=True), 0.5 + 0.02 * k, 1.0)
        self.assertEqual(self.c.estado, controle.SEGUINDO)

    def test_um_quadro_so_nao_conta(self):
        self.c.atualizar(det(0.0, box=True), 3.0, 100.0)
        for k in range(4):
            self.c.atualizar(det(0.0), 3.02 + 0.02 * k, 101.0 + k)
        self.c.atualizar(det(0.0, box=True), 3.12, 106.0)
        self.assertEqual(self.c.estado, controle.SEGUINDO)

    def test_box_piscando_conta(self):
        # 03/12: chegando torto, o box piscou sim/nao/sim/nao e nunca deu 2 quadros seguidos
        for k, b in enumerate((True, False, True)):
            self.c.atualizar(det(-0.26, cruzamento=True, box=b), 3.0 + 0.02 * k, 100.0 + k)
        self.assertTrue(self.c.no_box)
        self.assertEqual(self.c.estado, controle.AVANCANDO)

    def test_sem_encoder_para_pelo_tempo(self):
        self.c.atualizar(det(0.0), 3.0)
        self.c.atualizar(det(None), 3.02)
        self.c.atualizar(det(None), 3.02 + self.cfg["controle"]["avanco_s"] + 0.01)
        self.assertEqual(self.c.estado, controle.PARADO)

    def test_encoder_parado_tem_tempo_maximo(self):
        self.c.atualizar(det(0.0), 3.0, 50.0)
        self.c.atualizar(det(None), 3.02, 50.0)
        self.c.atualizar(det(None), 3.02 + self.cfg["controle"]["avanco_s"] + 0.5, 50.0)
        self.assertEqual(self.c.estado, controle.AVANCANDO, "com encoder, o tempo curto nao vale")
        self.c.atualizar(det(None), 3.02 + self.cfg["controle"]["avanco_max_s"] + 0.01, 50.0)
        self.assertEqual(self.c.estado, controle.PARADO)


class TestDestravar(unittest.TestCase):
    """29/11: mandando ~50 % de PWM o robo ficou 8 s parado na largada (encoder parado) ate um empurrao."""

    def setUp(self):
        self.cfg = configuracao.carregar_config(ajustes=ajustes_casa())
        self.cc = self.cfg["controle"]
        self.c = controle.Controlador(self.cc, self.cfg["parada"])
        self.c.iniciar(0.0)

    def _passos(self, t0, t1, dist=lambda t: 0.0):
        r = None
        t = t0
        while t <= t1 + 1e-9:
            r = self.c.atualizar(det(0.0), t, dist(t))
            t += 0.02
        return r

    def test_soma_forca_aos_poucos_e_tira_quando_anda(self):
        a = self.cc["destravar_apos_s"]
        esq0, _, info = self._passos(0.0, a - 0.04)
        self.assertEqual(info["destravar"], 0.0)
        esq, dir_, info = self._passos(a - 0.02, a + 0.3)
        self.assertGreater(info["destravar"], 0.1)
        self.assertGreater(esq, esq0 + 0.1)
        self.assertLessEqual(info["destravar"], self.cc["destravar_max"] + 1e-9)
        _, _, info = self._passos(a + 0.32, a + 0.4, dist=lambda t: 5.0 + 20 * t)    # andou: sem forca extra
        self.assertEqual(info["destravar"], 0.0)

    def test_desiste_se_o_encoder_nunca_anda(self):
        fim = self.cc["destravar_apos_s"] + self.cc["destravar_max"] / self.cc["destravar_taxa"]
        _, _, info = self._passos(0.0, fim + self.cc["destravar_desiste_s"] + 0.1)
        self.assertEqual(info["destravar"], 0.0)
        self.assertTrue(self.c.destravar_desistiu)
        self.c.iniciar(10.0)                                                 # nova largada: volta a valer
        self.assertFalse(self.c.destravar_desistiu)

    def test_volta_a_valer_quando_o_encoder_conta_de_novo(self):
        fim = self.cc["destravar_apos_s"] + self.cc["destravar_max"] / self.cc["destravar_taxa"]
        self._passos(0.0, fim + self.cc["destravar_desiste_s"] + 0.1)
        self.assertTrue(self.c.destravar_desistiu)
        self._passos(3.0, 3.5, dist=lambda t: 10.0 * (t - 3.0))              # empurraram: andou
        self.assertFalse(self.c.destravar_desistiu)
        _, _, info = self._passos(3.52, 4.4, dist=lambda t: 5.0)             # travou de novo: ajuda de novo
        self.assertGreater(info["destravar"], 0.1)

    def test_sem_encoder_nao_mexe(self):
        t = 0.0
        while t < 2.0:
            _, _, info = self.c.atualizar(det(0.0), t)
            self.assertEqual(info["destravar"], 0.0)
            t += 0.02


class TestOdometro(unittest.TestCase):

    def test_usa_o_encoder_que_mais_contou(self):
        o = controle.Odometro(36.0)
        self.assertIsNone(o.atualizar({"enc_e": 10, "enc_d": 0}))       # antes de zerar na largada
        o.zerar({"enc_e": 100, "enc_d": 7})
        self.assertAlmostEqual(o.atualizar({"enc_e": 460, "enc_d": 7}), 10.0)   # direito parado (29/11)
        self.assertAlmostEqual(o.atualizar({"enc_e": 280, "enc_d": 7}), 15.0)   # girando de volta: soma
        self.assertIsNone(o.atualizar(None))
        self.assertIsNone(controle.Odometro(0).atualizar({"enc_e": 1, "enc_d": 1}))


class TestZonaMorta(unittest.TestCase):

    def test_zero_continua_zero_e_pequeno_vira_minimo(self):
        self.assertEqual(controle.compensar_zona_morta(0.0, 0.0, 0.18), (0.0, 0.0))
        e, d = controle.compensar_zona_morta(0.10, 0.02, 0.18)
        self.assertAlmostEqual(e, 0.18 + 0.82 * 0.10)
        self.assertAlmostEqual(d, 0.18 + 0.82 * 0.02)          # roda de dentro devagar, mas girando

    def test_sinal_limite_e_desligada(self):
        e, d = controle.compensar_zona_morta(-0.27, 1.0, 0.18)
        self.assertAlmostEqual(e, -(0.18 + 0.82 * 0.27))
        self.assertAlmostEqual(d, 1.0)
        self.assertEqual(controle.compensar_zona_morta(0.3, -0.2, 0.0), (0.3, -0.2))

    def test_trim_reforca_um_lado(self):
        e, d = controle.compensar_zona_morta(0.10, 0.10, 0.18, trim=0.1)
        self.assertGreater(e, d)

    def test_direcao_continua_proporcional(self):
        # diferenca entre as rodas preservada (escala 0,82): a correcao nao "trava" a roda de dentro
        e1, d1 = controle.compensar_zona_morta(0.15, 0.05, 0.18)
        self.assertAlmostEqual(e1 - d1, 0.82 * 0.10)


class TestFreioFinal(unittest.TestCase):

    def test_desarma_uma_vez_depois_do_freio(self):
        f = controle.FreioFinal(0.5)
        self.assertFalse(f.hora_de_desarmar(10.0))
        f.parou(10.0)
        self.assertFalse(f.hora_de_desarmar(10.4))
        self.assertTrue(f.hora_de_desarmar(10.5))
        self.assertFalse(f.hora_de_desarmar(11.0))

    def test_sem_freio_desarma_na_hora(self):
        f = controle.FreioFinal(0.0)
        f.parou(3.0)
        self.assertTrue(f.hora_de_desarmar(3.0))

    def test_nova_largada_cancela(self):
        f = controle.FreioFinal(0.5)
        f.parou(1.0)
        f.cancelar()
        self.assertFalse(f.hora_de_desarmar(2.0))


if __name__ == "__main__":
    unittest.main()


class TestVelocidadePelaPista(unittest.TestCase):
    """D-070: maximo so na reta confirmada, freia pela tendencia da faixa de longe, segura o pico num S e o giro de
    busca ganha forca se nao acha a linha (config.json da competicao)."""

    def setUp(self):
        self.cfg = configuracao.carregar_config()
        self.cc = self.cfg["controle"]
        self.c = controle.Controlador(self.cc, self.cfg["parada"])
        self.c.iniciar(0.0)
        self.t = 0.0

    def passo(self, d, n=1, dt=0.017):
        for _ in range(n):
            self.t += dt
            esq, dir_, info = self.c.atualizar(d, self.t)
        return esq, dir_, info

    def test_reta_confirmada_vai_a_v_reta(self):
        _, _, info = self.passo(det(0.0, 0.0), 8)          # 0,14 s: ainda nao confirmou
        self.assertFalse(self.c.reta)
        self.assertLessEqual(info["v"], self.cc["v_max"] + 1e-9)
        esq, dir_, info = self.passo(det(0.02, 0.03), 60)
        self.assertTrue(self.c.reta)
        self.assertGreater(info["v"], self.cc["v_max"] + 0.05)   # D-091: v_reta 0,75 com v_max 0,65
        self.assertGreater(min(esq, dir_), self.cc["v_max"], "as duas rodas acima de v_max")

    def test_so_a_faixa_de_perto_nao_confirma_reta(self):
        _, _, info = self.passo(det(0.0, 0.0, n_validos=2), 60)    # nao enxerga longe: pode ter curva logo ali
        self.assertFalse(self.c.reta)
        self.assertLessEqual(info["v"], self.cc["v_max"] + 1e-9)

    def test_curva_aparecendo_longe_freia_no_mesmo_quadro(self):
        _, _, info = self.passo(det(0.0, 0.0), 60)
        v_reta = info["v"]
        _, _, info = self.passo(det(0.02, 0.3))
        self.assertFalse(self.c.reta)
        self.assertLess(info["v"], v_reta - 0.15)

    def test_tendencia_do_longe_freia_antes(self):
        # a faixa de longe sai do meio quadro a quadro (curva chegando): freia mais do que pelo valor de agora
        sem = controle.Controlador(dict(self.cc, prever_s=0.0), self.cfg["parada"])
        sem.iniciar(0.0)
        t = 0.0
        for k in range(60):
            t += 0.017
            d = det(0.0, 0.0)
            self.c.atualizar(d, t)
            sem.atualizar(d, t)
        for k in range(1, 9):
            t += 0.017
            d = det(0.0, 0.025 * k)
            v_com = self.c.atualizar(d, t)[2]["v"]
            v_sem = sem.atualizar(d, t)[2]["v"]
        self.assertLess(v_com, v_sem - 0.03)

    def test_no_s_nao_acelera_entre_as_curvas(self):
        self.passo(det(0.3, 0.5), 30)                       # curva
        _, _, info = self.passo(det(0.05, 0.05), 6)         # 0,1 s de reta antes da proxima curva
        self.assertLess(info["v"], self.cc["v_max"] - 0.05)
        _, _, info = self.passo(det(0.0, 0.0), 60)          # reta de verdade: volta a correr
        self.assertGreater(info["v"], self.cc["v_max"])

    def test_busca_ganha_forca_se_nao_acha_a_linha(self):
        self.passo(det(-0.6, -0.8), 5)
        esq, dir_, _ = self.passo(det(None))
        self.assertEqual(self.c.estado, controle.BUSCANDO)
        self.assertAlmostEqual(dir_, self.cc["v_busca"], delta=0.02)
        esq, dir_, _ = self.passo(det(None), 50)             # ~0,85 s sem achar
        # D-082: a roda de dentro fica freada so freio_dentro_max_s; depois anda (girar em volta dela travava)
        lim = self.cc.get("freio_dentro_max_s", 0.0)
        self.assertEqual(esq, self.cc["roda_dentro_apos_freio"] if 0 < lim < 0.8 else 0.0)
        self.assertGreater(dir_, self.cc["v_busca"] + 0.2)
        self.assertLessEqual(dir_, self.cc["busca_v_max"] + 1e-9)

    def test_desligado_na_pista_de_casa(self):
        cfg = configuracao.carregar_config(ajustes=ajustes_casa())
        c = controle.Controlador(cfg["controle"], cfg["parada"])
        c.iniciar(0.0)
        for k in range(80):
            _, _, info = c.atualizar(det(0.0, 0.0), 0.017 * (k + 1))
        self.assertFalse(c.reta)
        self.assertAlmostEqual(info["v"], cfg["controle"]["v_max"], delta=1e-6)


class TestRitmoDeQuadros(unittest.TestCase):
    """D-088 (21:13/21:19): a Jetson rodou a 34-38 fps em vez de 60; com o atraso o robo ziguezagueava e perdia a
    linha. Quadros lentos: correcao e velocidade acima de v_min encolhem (config.json da competicao)."""

    def setUp(self):
        self.cfg = configuracao.carregar_config()
        self.cc = self.cfg["controle"]

    def rodar(self, dt, d, n=60):
        c = controle.Controlador(self.cc, self.cfg["parada"])
        t = 0.0
        for _ in range(20):                       # esperando a largada: o ritmo ja e medido
            t += dt
            c.atualizar(det(0.0, 0.0), t)
        c.iniciar(t)
        for _ in range(n):
            t += dt
            esq, dir_, info = c.atualizar(d, t)
        return c, info

    def test_60_fps_nao_muda_nada(self):
        c, info = self.rodar(1 / 60.0, det(0.2, 0.3))
        self.assertAlmostEqual(c.fator_quadro(), 1.0)
        self.assertAlmostEqual(info["fator_quadro"], 1.0)

    def test_jetson_lenta_corrige_e_anda_menos(self):
        _, rapido = self.rodar(1 / 60.0, det(0.2, 0.3))
        c, lento = self.rodar(0.025, det(0.2, 0.3), n=40)          # 40 fps (21:19)
        self.assertAlmostEqual(c.fator_quadro(), 0.0185 / 0.025, places=2)
        self.assertLess(abs(lento["u"]), abs(rapido["u"]) * 0.8)
        self.assertLess(lento["v"], rapido["v"])
        self.assertGreaterEqual(lento["v"], self.cc["v_min"] - 1e-9)    # nunca abaixo de v_min (degraus)
        c, muito = self.rodar(0.08, det(0.2, 0.3), n=15)           # 12 fps: para no minimo
        self.assertAlmostEqual(c.fator_quadro(), self.cc["quadro_fator_min"])

    def test_pausa_longa_nao_conta(self):
        c, _ = self.rodar(1 / 60.0, det(0.0, 0.0))
        c.atualizar(det(0.0, 0.0), c.t_quadro + 2.0)              # parado 2 s (pausa): nao e quadro lento
        self.assertAlmostEqual(c.fator_quadro(), 1.0)


class TestFreioDaRodaDeFora(unittest.TestCase):
    """D-091 (05/12 cedo): saindo rapido da reta longa para a curva fechada, a roda de fora a 0,7-0,8 mantinha o
    embalo (~100 cm/s), o robo passava da curva e a busca pegava outro trecho da pista."""

    def rodar(self, depois_s, **aj):
        cfg = configuracao.carregar_config(ajustes={"controle": dict({"quadro_ref_s": 0.0}, **aj)})
        c = controle.Controlador(cfg["controle"], cfg["parada"])
        c.iniciar(0.0)
        t = 0.0
        for _ in range(90):                         # reta confirmada
            t += 1 / 60.0
            c.atualizar(det(0.01, 0.0), t)
        self.assertTrue(c.reta)
        for _ in range(int(depois_s * 60)):         # trecho sem reta, antes da curva
            t += 1 / 60.0
            c.atualizar(det(0.12, 0.25), t)
        for _ in range(3):                          # a curva fechada para a direita aparece
            t += 1 / 60.0
            esq, dir_, info = c.atualizar(det(0.4, 0.66), t)
        return esq, dir_

    def test_logo_depois_da_reta_a_roda_de_fora_freia(self):
        esq, dir_ = self.rodar(0.1, fora_saida_reta_s=0.0)
        self.assertGreater(esq, 0.6)                # sem a D-091: de fora a 0,7-0,8
        esq, dir_ = self.rodar(0.1, fora_saida_reta_s=0.5, fora_saida_reta_max=0.45)
        self.assertLessEqual(esq, 0.45 + 1e-9)
        self.assertLessEqual(dir_, controle.FREADA)  # a de dentro continua freada: gira para a direita

    def test_rapido_pelo_encoder_sem_reta_confirmada(self):
        # D-092 (07:54): curvinha para a esquerda antes da curva fechada; sem reta confirmada, a 79 cm/s pelo encoder
        def rodar(**aj):
            cfg = configuracao.carregar_config(ajustes={"controle": dict({"quadro_ref_s": 0.0}, **aj)})
            c = controle.Controlador(cfg["controle"], cfg["parada"])
            c.iniciar(0.0)
            t, d = 0.0, 0.0
            for k in range(60):                     # curvinha: nunca confirma a reta, a 80 cm/s
                t += 1 / 60.0
                d += 80.0 / 60.0
                c.atualizar(det(-0.15 if k % 20 < 10 else 0.15, -0.3), t, d)
            self.assertFalse(c.reta)
            for _ in range(3):                      # a curva fechada para a direita aparece
                t += 1 / 60.0
                d += 80.0 / 60.0
                esq, dir_, _ = c.atualizar(det(0.4, 0.66), t, d)
            return esq, dir_
        self.assertGreater(rodar(fora_saida_reta_s=0.5)[0], 0.6)              # so a D-091: nao age
        esq, dir_ = rodar(fora_saida_reta_s=0.5, fora_saida_cm_s=70.0)
        self.assertLessEqual(esq, 0.45 + 1e-9)
        self.assertGreater(rodar(fora_saida_reta_s=0.5, fora_saida_cm_s=90.0)[0], 0.6)   # abaixo do limite

    def test_longe_da_reta_nao_muda(self):
        esq, _ = self.rodar(1.0, fora_saida_reta_s=0.5, fora_saida_reta_max=0.45)
        self.assertGreater(esq, 0.6)


class TestCruzamentosComContinuacao(unittest.TestCase):
    """D-071: pista com cruzamentos e curvas de linha deitada (config.json da competicao + cruzamentos true, exigindo
    ver a linha continuar acima da faixa larga). A pista oficial nao tem cruzamentos: fica pronto caso precise."""

    def setUp(self):
        self.cfg = configuracao.carregar_config(ajustes={"controle": {
            "cruzamentos": True, "cruzamento_exige_continuacao": True}})
        self.c = controle.Controlador(self.cfg["controle"], self.cfg["parada"])
        self.c.iniciar(0.0)

    def _reto(self, t0=1.0, n=10):
        for k in range(n):
            self.c.atualizar(det(0.03, 0.02), t0 + 0.017 * k)
        return t0 + 0.017 * n

    def test_cruzamento_visto_segue_reto_e_ignora_os_bracos(self):
        t = self._reto()
        for k in range(4):                                      # faixa larga com a linha continuando acima
            d = det(0.05, 0.02, cruzamento=True)
            d["cruzamento_continua"] = True
            self.c.atualizar(d, t + 0.017 * k)
        self.c.atualizar(det(None, cruzamento=True), t + 0.1)
        self.assertEqual(self.c.estado, controle.AVANCANDO)
        for k in range(4):                                      # braco do cruzamento a direita
            self.c.atualizar(det(0.64, 0.64, n_validos=1), t + 0.12 + 0.017 * k)
        self.assertEqual(self.c.estado, controle.AVANCANDO)

    def test_faixa_larga_sem_continuacao_e_curva(self):
        # saindo de uma curva com a linha deitada ("larga") e sem nada acima: nao segue reto como cruzamento
        for k in range(8):
            self.c.atualizar(det(0.3, 0.45), 1.0 + 0.03 * k)
        self.c.atualizar(det(None, cruzamento=True), 1.3)
        self.assertEqual(self.c.estado, controle.BUSCANDO)
        self.assertGreater(self.c.ultimo_lado, 0)

    def test_reta_que_acaba_numa_curva_gira_para_a_linha_ao_lado(self):
        t = self._reto()
        self.c.atualizar(det(None, cruzamento=True), t)          # linha deitada, sem continuacao
        self.assertEqual(self.c.estado, controle.AVANCANDO)
        for k in range(3):
            self.c.atualizar(det(0.64, 0.64, n_validos=1), t + 0.05 + 0.017 * k)
        self.assertEqual(self.c.estado, controle.BUSCANDO)
        self.assertGreater(self.c.ultimo_lado, 0)

    def test_memoria_do_cruzamento_expira(self):
        t = self._reto()
        d = det(0.03, 0.02, cruzamento=True)
        d["cruzamento_continua"] = True
        self.c.atualizar(d, t)
        t = self._reto(t + 0.02, n=80)                           # 1,4 s depois, outra faixa larga sem continuacao
        self.c.atualizar(det(None, cruzamento=True), t)
        self.assertEqual(self.c.estado, controle.AVANCANDO)
        self.assertFalse(self.c.avanco_cruz)

    def test_box_cheio_vale_com_cruzamentos(self):
        for k in range(150):
            self.c.atualizar(det(0.0), 1.0 + 0.017 * k)
        for k in range(3):
            d = det(None)
            d.update(box_cheio=True, box_centro=0.05)
            self.c.atualizar(d, 3.6 + 0.017 * k)
        self.assertTrue(self.c.no_box)


class TestGiroPelaVelocidade(unittest.TestCase):
    """D-072: w = v x curvatura. Na reta confirmada (v acima de v_max) a mesma linha deslocada pede mais giro."""

    def _diferenca(self, giro):
        cfg = configuracao.carregar_config(ajustes={"controle": {"giro_pela_velocidade": giro}})
        c = controle.Controlador(cfg["controle"], cfg["parada"])
        c.iniciar(0.0)
        t = 0.0
        for _ in range(60):                                   # reta confirmada com a linha um pouco a direita
            t += 0.017
            esq, dir_, info = c.atualizar(det(0.06, 0.06), t)
        return esq - dir_, info["v"], cfg["controle"]

    def test_mais_giro_em_velocidade_alta(self):
        com, v, cc = self._diferenca(True)
        sem, _, _ = self._diferenca(False)
        self.assertGreater(v, cc["v_max"])
        self.assertAlmostEqual(com / sem, v / cc["v_max"], delta=0.02)

    def test_abaixo_de_v_max_nao_muda(self):
        cfg = configuracao.carregar_config()
        a = controle.Controlador(cfg["controle"], cfg["parada"])
        b = controle.Controlador(dict(cfg["controle"], giro_pela_velocidade=False), cfg["parada"])
        a.iniciar(0.0)
        b.iniciar(0.0)
        for k in range(30):
            ra = a.atualizar(det(-0.5, -0.8), 0.017 * (k + 1))
            rb = b.atualizar(det(-0.5, -0.8), 0.017 * (k + 1))
        self.assertEqual(ra[:2], rb[:2])


class TestBuscaInverte(unittest.TestCase):
    """D-073: a busca dura ate tempo_busca_s e, sem achar a linha em busca_inverter_s, gira para o outro lado."""

    def setUp(self):
        self.cfg = configuracao.carregar_config()
        self.cc = self.cfg["controle"]
        self.c = controle.Controlador(self.cc, self.cfg["parada"])
        self.c.iniciar(0.0)
        for k in range(5):
            self.c.atualizar(det(-0.6, -0.9), 1.0 + 0.017 * k)       # grampo para a esquerda

    def test_inverte_uma_vez_e_desiste_no_tempo(self):
        t, lados = 1.1, []
        while t < 1.1 + self.cc["tempo_busca_s"] + 0.2 and self.c.estado != controle.PARADO:
            esq, dir_, _ = self.c.atualizar(det(None), t)
            lados.append((round(t - 1.1, 2), "E" if dir_ > esq else "D", max(esq, dir_)))
            t += 0.017
        self.assertEqual(self.c.estado, controle.PARADO)
        self.assertEqual(lados[0][1], "E")
        trocas = [i for i in range(1, len(lados)) if lados[i][1] != lados[i - 1][1]]
        self.assertEqual(len(trocas), 1)
        t_troca, _, forca = lados[trocas[0]]
        self.assertAlmostEqual(t_troca, self.cc["busca_inverter_s"], delta=0.05)
        self.assertAlmostEqual(forca, self.cc["v_busca"], delta=0.02)    # a rampa recomeca no lado novo
        self.assertGreaterEqual(lados[-1][0], self.cc["tempo_busca_s"] - 0.05)

    def test_acha_a_linha_do_lado_novo(self):
        t = 1.1
        while t < 1.1 + self.cc["busca_inverter_s"] + 0.1:
            self.c.atualizar(det(None), t)
            t += 0.017
        for k in range(3):
            self.c.atualizar(det(0.7, 0.8, n_validos=3), t + 0.017 * k)
        self.assertEqual(self.c.estado, controle.SEGUINDO)


class TestBuscaMemoria(unittest.TestCase):
    """D-104/D-105 (pista conhecida): onde a linha sempre some, a busca gira forte desde o inicio para o lado de
    sempre; na 1a busca no U, o encoder passa a valer a posicao medida."""

    def novo(self, **aj):
        cfg = configuracao.carregar_config(ajustes={"controle": dict({"quadro_ref_s": 0.0}, **aj)})
        c = controle.Controlador(cfg["controle"], cfg["parada"])
        c.iniciar(0.0)
        return c, cfg["controle"]

    def perder(self, c, dist, erro=0.8, t0=1.0):
        """Segue com a linha indo para um lado e perde; devolve (esq, dir) dos 3 primeiros quadros da busca."""
        t = t0
        for k in range(5):
            c.atualizar(det(erro, erro * 1.1), t, dist)
            t += 0.017
        out = []
        for k in range(3):
            esq, dir_, info = c.atualizar(det(None), t, dist)
            out.append((esq, dir_, info))
            t += 0.017
        self.assertEqual(c.estado, controle.BUSCANDO)
        return out

    def test_gira_forte_no_ponto_conhecido(self):
        m = dict(buscas_memoria=[[1430, 1480, 1]], busca_memoria_v=0.8)
        c, cc = self.novo(**m)
        esq, dir_, info = self.perder(c, 1450)[0]
        self.assertAlmostEqual(esq, 0.8)                 # direita: a esquerda e a de fora
        self.assertLessEqual(dir_, 0.05)
        self.assertTrue(info.get("busca_memoria"))
        c, cc = self.novo(**m)                            # fora do trecho: a de sempre
        esq, _, info = self.perder(c, 1300)[0]
        self.assertAlmostEqual(esq, cc["v_busca"])
        self.assertNotIn("busca_memoria", info)
        c, cc = self.novo(**m)                            # a imagem manda girar para o outro lado: vale a imagem
        _, dir_, info = self.perder(c, 1450, erro=-0.8)[0]
        self.assertAlmostEqual(dir_, cc["v_busca"])
        c, cc = self.novo(buscas_memoria=[[1430, 1480, 1]])   # busca_memoria_v 0 = desligado
        esq, _, _ = self.perder(c, 1450)[0]
        self.assertAlmostEqual(esq, cc["v_busca"])

    def test_depois_de_inverter_volta_ao_normal(self):
        c, cc = self.novo(buscas_memoria=[[1430, 1480, 1]], busca_memoria_v=0.8)
        self.perder(c, 1450)
        t = 1.2
        while t < 1.1 + cc["busca_inverter_s"] + 0.05:
            c.atualizar(det(None), t, 1450)
            t += 0.017
        esq, dir_, info = c.atualizar(det(None), t, 1450)
        self.assertAlmostEqual(dir_, cc["v_busca"], delta=0.02)
        self.assertNotIn("busca_memoria", info)

    def test_ancora_no_u(self):
        c, _ = self.novo(ancora_busca=[930, 1040, 985], zonas_lentas=[[1355, 1500, 0.45]])
        info = self.perder(c, 1010)[0][2]
        self.assertAlmostEqual(info["ancora"], -25.0)
        self.assertAlmostEqual(c.dist, 985.0)
        for k in range(5):                                # achou a linha: segue com o encoder corrigido
            c.atualizar(det(0.0, 0.0), 2.0 + 0.017 * k, 1100 + k)
        self.assertAlmostEqual(c.dist, 1079.0)
        info = self.perder(c, 1030, t0=3.0)[0][2]         # 2a busca na janela: nao ancora de novo
        self.assertNotIn("ancora", info)
        self.assertAlmostEqual(c.dist, 1005.0)
        for k in range(10):                               # 1390 do encoder = 1365 da pista: zona lenta
            _, _, info = c.atualizar(det(0.0, 0.0), 4.0 + 0.017 * k, 1390)
        self.assertEqual(c.estado, controle.SEGUINDO)
        self.assertTrue(info.get("zona_lenta"))
        for k in range(10):                               # 1510 do encoder = 1485 da pista: ainda nela
            _, _, info = c.atualizar(det(0.0, 0.0), 5.0 + 0.017 * k, 1510)
        self.assertTrue(info.get("zona_lenta"))

    def test_ancora_fora_da_janela_ou_desligada(self):
        c, _ = self.novo(ancora_busca=[930, 1040, 985])
        info = self.perder(c, 900)[0][2]
        self.assertNotIn("ancora", info)
        self.assertAlmostEqual(c.dist, 900.0)
        c, _ = self.novo()
        self.perder(c, 1010)
        self.assertAlmostEqual(c.dist, 1010.0)


class TestBuscaLadoLonge(unittest.TestCase):
    """D-098: a linha some atravessada (perto de um lado, longe do outro e mais longe do meio): a busca vai para o
    lado da de longe, para onde a linha vai."""

    def lado_da_busca(self, erro, erro_longe, **aj):
        cfg = configuracao.carregar_config(ajustes={"controle": aj})
        c = controle.Controlador(cfg["controle"], cfg["parada"])
        c.iniciar(0.0)
        t = 1.0
        for _ in range(3):
            c.atualizar(det(erro, erro_longe, n_validos=2), t)
            t += 1 / 60.0
        esq, dir_, _ = c.atualizar(det(None), t)
        self.assertEqual(c.estado, controle.BUSCANDO)
        return "E" if dir_ > esq else "D"

    def test_linha_atravessada_busca_para_onde_ela_vai(self):
        # 11:54, 1542 cm: perto +0,14, longe -0,53
        self.assertEqual(self.lado_da_busca(0.14, -0.53, busca_lado_longe=True), "E")
        self.assertEqual(self.lado_da_busca(-0.14, 0.53, busca_lado_longe=True), "D")

    def test_desligado_e_como_antes(self):
        self.assertEqual(self.lado_da_busca(0.14, -0.53), "D")

    def test_resto_igual(self):
        # mesmo lado, ou a de longe mais perto do meio que a de perto: vale a de perto
        self.assertEqual(self.lado_da_busca(0.3, 0.8, busca_lado_longe=True), "D")
        self.assertEqual(self.lado_da_busca(0.6, -0.2, busca_lado_longe=True), "D")
        self.assertEqual(self.lado_da_busca(-0.6, 0.2, busca_lado_longe=True), "E")
        # de perto na borda e a de longe do outro lado: o outro braco do U (D-084), vale a de perto
        self.assertEqual(self.lado_da_busca(0.5, -0.7, busca_lado_longe=True), "D")


class TestAntecipaCurva(unittest.TestCase):
    """D-093: a linha acima da ROI ja fora do meio so aumenta a severidade (freia); o rumo continua o da ROI."""

    def rodar(self, antecipa, **aj):
        cfg = configuracao.carregar_config(ajustes=ajustes_casa(controle=dict({"v_reta": 0.0}, **aj)))
        c = controle.Controlador(cfg["controle"], cfg["parada"])
        c.iniciar(0.0)
        t = 0.0
        for _ in range(60):
            t += 1 / 60.0
            d = det(0.05, 0.05)
            d["antecipa"] = antecipa
            esq, dir_, info = c.atualizar(d, t)
        return esq, dir_

    def test_freia_sem_mudar_o_rumo(self):
        e0, d0 = self.rodar(None, antecipa_peso=1.0)
        e1, d1 = self.rodar(0.6, antecipa_peso=1.0)
        self.assertLess(e1 + d1, e0 + d0 - 0.1)                     # mais devagar
        self.assertGreaterEqual(e1, d1)                              # continua virando para o lado da ROI (direita)
        self.assertAlmostEqual(e1 - d1, e0 - d0, delta=0.05)

    def test_peso_zero_nao_muda(self):
        self.assertEqual(self.rodar(0.6, antecipa_peso=0.0), self.rodar(None, antecipa_peso=0.0))


class TestAntecipaVelocidade(unittest.TestCase):
    """D-099 (12:20): quanto mais rapido, mais alto ele olha. Acima de antecipa_v_de, o maior desvio das sub-faixas acima
    da ROI (ate a fracao (v - de) / (ate - de) delas) entra na severidade: so freia, o rumo continua o da ROI."""

    LONGE = [0.0, 0.0, 0.05, 0.1, 0.6, 1.0]          # grampo: a linha so vira la em cima
    PERTO = [0.5, 0.6, 0.7, 0.8, 1.0, 1.0]

    def rodar(self, perfil, dist=None, quadros=90, erro=0.02, **aj):
        a = dict({"quadro_ref_s": 0.0, "v_reta": 0.9, "antecipa_v_de": 0.66, "antecipa_v_ate": 0.85}, **aj)
        cfg = configuracao.carregar_config(ajustes={"controle": a})
        c = controle.Controlador(cfg["controle"], cfg["parada"])
        c.iniciar(0.0)
        t = 0.0
        for i in range(quadros):                      # reta confirmada, v_reta; o perfil so no ultimo quadro
            t += 1 / 60.0
            d = det(erro, erro)
            d["antecipa_perfil"] = perfil if i == quadros - 1 else [0.0] * 6
            esq, dir_, info = c.atualizar(d, t, dist)
        return esq, dir_, info

    def test_rapido_ve_o_grampo_la_em_cima_e_freia(self):
        e0, d0, i0 = self.rodar([0.0] * 6)
        e1, d1, i1 = self.rodar(self.LONGE)
        self.assertGreater(i0["v"], 0.85)
        self.assertLess(i1["v"], 0.4)                                # severidade 1,0: ate v_min
        self.assertAlmostEqual(i1["antecipa_v"], 1.0)
        self.assertAlmostEqual(e1 - d1, e0 - d0, delta=0.05)         # o rumo nao muda

    def test_devagar_nao_olha(self):
        e0, d0, i0 = self.rodar([0.0] * 6, v_reta=0.6)
        e1, d1, i1 = self.rodar(self.PERTO, v_reta=0.6)
        self.assertEqual((e1, d1), (e0, d0))
        self.assertNotIn("antecipa_v", i1)

    def test_mais_rapido_olha_mais_alto(self):
        # a 0,75: (0,75 - 0,66) / (0,85 - 0,66) = 47 % -> 3 das 6 sub-faixas: o grampo la em cima ainda nao conta
        _, _, i = self.rodar(self.LONGE, v_reta=0.75)
        self.assertAlmostEqual(i["antecipa_v"], 0.05)
        self.assertGreater(i["v"], 0.6)
        _, _, i = self.rodar(self.PERTO, v_reta=0.75)                # curva ja perto: conta
        self.assertLess(i["v"], 0.4)

    def test_so_na_zona(self):
        z = dict(antecipa_v_zona=[1250, 1480])
        self.assertLess(self.rodar(self.LONGE, dist=1400, **z)[2]["v"], 0.4)
        self.assertGreater(self.rodar(self.LONGE, dist=1000, **z)[2]["v"], 0.85)
        self.assertGreater(self.rodar(self.LONGE, dist=None, **z)[2]["v"], 0.85)   # sem encoder: nada muda
        self.assertLess(self.rodar(self.LONGE, dist=1000)[2]["v"], 0.4)           # sem zona: a volta toda

    def test_desligado_por_padrao(self):
        cfg = configuracao.carregar_config()
        self.assertEqual(cfg["controle"]["antecipa_v_de"], 0.0)
        e0, d0, _ = self.rodar([0.0] * 6, antecipa_v_de=0.0)
        e1, d1, _ = self.rodar(self.LONGE, antecipa_v_de=0.0)
        self.assertEqual((e1, d1), (e0, d0))


class TestReSoNaDireita(unittest.TestCase):
    """D-094 (tudo ou nada): curva fechada mais fechada com a roda de dentro dando re, so a direita (a esquerda nao
    da re, D-066)."""

    def rodar(self, erro, **aj):
        cfg = configuracao.carregar_config(ajustes=ajustes_casa(controle=dict(
            {"giro_max": 0.75, "roda_fora_max": 1.0, "freio_dentro_max_s": 0.0}, **aj)))
        c = controle.Controlador(cfg["controle"], cfg["parada"])
        c.iniciar(0.0)
        t = 0.0
        for _ in range(5):
            t += 1 / 60.0
            esq, dir_, _ = c.atualizar(det(erro, erro), t)
        return esq, dir_

    def test_curva_para_a_direita_a_direita_da_re(self):
        esq, dir_ = self.rodar(0.9, roda_dentro_min=-0.3, re_so_direita=True)
        self.assertAlmostEqual(dir_, -0.3, delta=1e-6)
        self.assertGreaterEqual(esq, 0.99)
        esq0, dir0 = self.rodar(0.9, roda_dentro_min=0.0)             # antes: freio
        self.assertGreater(esq - dir_, esq0 - dir0 + 0.2)

    def test_curva_para_a_esquerda_a_esquerda_so_freia(self):
        esq, dir_ = self.rodar(-0.9, roda_dentro_min=-0.3, re_so_direita=True)
        self.assertGreaterEqual(esq, 0.0)
        self.assertEqual((esq, dir_), self.rodar(-0.9, roda_dentro_min=0.0))

    def test_busca_para_a_esquerda_sem_re(self):
        cfg = configuracao.carregar_config(ajustes=ajustes_casa(controle={
            "busca_roda_dentro": -0.5, "re_so_direita": True, "freio_dentro_max_s": 0.0}))
        c = controle.Controlador(cfg["controle"], cfg["parada"])
        c.iniciar(0.0)
        c.atualizar(det(-0.8, -0.8), 0.02)
        esq, dir_, _ = c.atualizar(det(None), 0.04)
        self.assertEqual(c.estado, controle.BUSCANDO)
        self.assertGreaterEqual(esq, 0.0)                             # a de dentro (esquerda) fica em 0
        self.assertGreater(dir_, 0.0)

    def test_saindo_da_reta_freia_virando(self):
        # D-095 (tomada 1): logo depois da reta, na curva fechada para a direita, a de fora fica no freio da D-091
        # (0,45) e a de dentro da re: o robo perde o embalo e gira (no U o que decidia era a velocidade de entrada)
        cfg = configuracao.carregar_config(ajustes={"controle": {
            "quadro_ref_s": 0.0, "v_reta": 0.75, "fora_saida_reta_s": 0.5, "giro_max": 0.75, "roda_fora_max": 1.0,
            "roda_dentro_min": -0.3, "re_so_direita": True}})
        c = controle.Controlador(cfg["controle"], cfg["parada"])
        c.iniciar(0.0)
        t = 0.0
        for _ in range(90):
            t += 1 / 60.0
            c.atualizar(det(0.01, 0.0), t)
        self.assertTrue(c.reta)
        for _ in range(4):
            t += 1 / 60.0
            esq, dir_, _ = c.atualizar(det(0.45, 0.65), t)
        self.assertLessEqual(esq, 0.45 + 1e-9)
        self.assertLess(dir_, -0.1)


class TestZonaLenta(unittest.TestCase):
    """D-096 (tomada 1, pista conhecida): antes do U do fim da reta longa, velocidade no maximo zona_lenta_v."""

    def v_em(self, dist, **aj):
        cfg = configuracao.carregar_config(ajustes={"controle": dict({"quadro_ref_s": 0.0, "v_reta": 0.9}, **aj)})
        c = controle.Controlador(cfg["controle"], cfg["parada"])
        c.iniciar(0.0)
        t = 0.0
        for _ in range(90):                         # reta confirmada
            t += 1 / 60.0
            _, _, info = c.atualizar(det(0.0, 0.0), t, dist)
        return info["v"]

    def test_so_dentro_da_zona(self):
        z = dict(zona_lenta_v=0.4, zona_lenta_de=780, zona_lenta_ate=1060)
        self.assertGreater(self.v_em(700, **z), 0.85)            # reta antes: v_reta
        self.assertAlmostEqual(self.v_em(900, **z), 0.4, places=6)
        self.assertGreater(self.v_em(1100, **z), 0.85)
        self.assertGreater(self.v_em(900), 0.85)                 # desligada: nada muda
        self.assertGreater(self.v_em(None, **z), 0.85)           # sem encoder: nada muda

    def test_outras_zonas_lentas(self):
        # D-103: [[de, ate, v], ...] cada uma como a zona lenta; junto com a zona lenta de sempre
        z = dict(zona_lenta_v=0.4, zona_lenta_de=780, zona_lenta_ate=1060, zonas_lentas=[[1360, 1500, 0.45]])
        self.assertAlmostEqual(self.v_em(900, **z), 0.4, places=6)
        self.assertAlmostEqual(self.v_em(1400, **z), 0.45, places=6)
        self.assertGreater(self.v_em(1300, **z), 0.85)
        self.assertGreater(self.v_em(1550, **z), 0.85)
        self.assertAlmostEqual(self.v_em(1400, zonas_lentas=[[1360, 1500, 0.45]]), 0.45, places=6)  # sem a de sempre
        self.assertGreater(self.v_em(None, zonas_lentas=[[0, 3000, 0.45]]), 0.85)                    # sem encoder

    def test_zona_rapida_com_v_max_e_roda_de_fora(self):
        # D-101: [de, ate, v_min, severidade_max, v_max, roda_fora_max]: so na zona, mais rapido e virada no limite maior
        def rodar(dist, erro):
            a = {"quadro_ref_s": 0.0, "v_max": 0.65, "v_reta": 0.0, "roda_fora_max": 0.8, "giro_max": 0.5,
                 "roda_dentro_min": 0.0,
                 "freio_dentro_max_s": 0.0, "acel_max": 0.0, "sev_decai": 0.0, "prever_s": 0.0,
                 "zonas_rapidas": [[0, 500, 0.26, 0.7, 0.85, 1.0]]}
            cfg = configuracao.carregar_config(ajustes={"controle": a})
            c = controle.Controlador(cfg["controle"], cfg["parada"])
            c.iniciar(0.0)
            t = 0.0
            for _ in range(30):
                t += 1 / 60.0
                esq, dir_, info = c.atualizar(det(erro, erro), t, dist)
            return round(esq, 6), round(dir_, 6), info["v"]
        self.assertAlmostEqual(rodar(300, 0.0)[2], 0.85)               # quase reta: v_max da zona
        self.assertAlmostEqual(rodar(700, 0.0)[2], 0.65)
        self.assertEqual(rodar(300, 0.9)[:2], (1.0, 0.0))              # virada no limite: teto da zona
        self.assertEqual(rodar(700, 0.9)[:2], (0.8, 0.0))
        self.assertEqual(rodar(None, 0.9)[:2], (0.8, 0.0))             # sem encoder: fora das zonas

    def test_saida_de_curva_acelera_antes(self):
        # D-102: curva fechada e depois reta; na saida marcada a velocidade chega antes a de reta
        def tempo_ate_v(dist, **aj):
            a = dict({"quadro_ref_s": 0.0, "v_reta": 0.9, "v_max": 0.65, "sev_decai": 1.5, "reta_confirma_s": 0.25,
                      "reta_sev": 0.2, "prever_s": 0.0, "acel_max": 2.0}, **aj)
            cfg = configuracao.carregar_config(ajustes={"controle": a})
            c = controle.Controlador(cfg["controle"], cfg["parada"])
            c.iniciar(0.0)
            t = 0.0
            for _ in range(30):                          # curva
                t += 1 / 60.0
                c.atualizar(det(0.8, 0.8), t, dist)
            t_fim = t
            for _ in range(120):                         # reta
                t += 1 / 60.0
                _, _, info = c.atualizar(det(0.0, 0.0), t, dist)
                if info["v"] >= 0.8:
                    return round(t - t_fim, 2)
            return None
        z = dict(saidas_reta=[[1600, 1760]], saida_sev_decai=6.0, saida_reta_confirma_s=0.1)
        normal = tempo_ate_v(1700)
        self.assertLess(tempo_ate_v(1700, **z), normal - 0.12)       # ~0,5 -> ~0,33 s (acel_max limita)
        self.assertEqual(tempo_ate_v(1500, **z), normal)                # fora da saida: igual
        self.assertEqual(tempo_ate_v(None, **z), normal)                # sem encoder: igual

    def test_roda_de_fora_no_u(self):
        # D-100: teto da roda de fora maior na volta, o de antes so no trecho lento do U
        def rodas(dist, **aj):
            a = dict({"quadro_ref_s": 0.0, "roda_fora_max": 1.0, "giro_max": 0.5, "roda_dentro_min": 0.0,
                      "freio_dentro_max_s": 0.0, "zona_lenta_v": 0.4, "zona_lenta_de": 780, "zona_lenta_ate": 1060},
                     **aj)
            cfg = configuracao.carregar_config(ajustes={"controle": a})
            c = controle.Controlador(cfg["controle"], cfg["parada"])
            c.iniciar(0.0)
            t = 0.0
            for _ in range(30):                         # curva fechada para a direita: virada no limite
                t += 1 / 60.0
                esq, dir_, _ = c.atualizar(det(0.9, 0.9), t, dist)
            return round(esq, 6), round(dir_, 6)
        self.assertEqual(rodas(500, zona_lenta_fora_max=0.8), (1.0, 0.0))
        self.assertEqual(rodas(900, zona_lenta_fora_max=0.8), (0.8, 0.0))
        self.assertEqual(rodas(900), (1.0, 0.0))                 # desligado: o teto da volta
        self.assertEqual(rodas(None, zona_lenta_fora_max=0.8), (1.0, 0.0))   # sem encoder: fora da zona

    def test_zona_rapida_curva_moderada_mais_rapida(self):
        def v(dist, **aj):
            cfg = configuracao.carregar_config(ajustes={"controle": dict({"quadro_ref_s": 0.0}, **aj)})
            c = controle.Controlador(cfg["controle"], cfg["parada"])
            c.iniciar(0.0)
            t = 0.0
            for _ in range(30):
                t += 1 / 60.0
                esq, dir_, info = c.atualizar(det(0.35, 0.35), t, dist)
            return info["v"], esq, dir_
        z = dict(zonas_rapidas=[[0, 280], [1600, 2100]], zona_rapida_v_min=0.32, zona_rapida_sev_max=0.85)
        self.assertGreater(v(100, **z)[0], v(100)[0] + 0.03)
        self.assertEqual(v(500, **z), v(500))                        # fora das zonas: igual
        self.assertEqual(v(100, zona_rapida_v_min=0.32), v(100))       # sem zonas: igual
        forte = dict(zonas_rapidas=[[0, 280, 0.32, 0.85], [1600, 2100, 0.35, 0.95]])
        self.assertEqual(v(100, **forte), v(100, **z))                 # valores da propria zona
        self.assertGreater(v(1800, **forte)[0], v(1800, **z)[0])
