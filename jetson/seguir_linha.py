"""Seguidor de linha: programa principal da Jetson Nano.

Evolucao do seguir_linha.py original (preservado em legado/). Mantem a ROI inferior, o erro
normalizado (-1 esquerda .. +1 direita), o rotulo ESQUERDA/RETO/DIREITA, "PROCURAR <lado>"
e as janelas de imagem e mascara.

Exemplos (ou use o Makefile na raiz do repositorio):
  python3 seguir_linha.py                          # camera CSI, so visualizacao
  python3 seguir_linha.py --fonte video.avi        # reprocessa um video (PC ou Jetson)
  python3 seguir_linha.py --gravar                 # grava quadros em dados/gravacoes/
  python3 seguir_linha.py --esp32 /dev/ttyUSB0 --sem-janela --log   # no carro
  python3 seguir_linha.py --mostrar-config         # parametros efetivos
  python3 seguir_linha.py --sem-janela --fotos 1   # pelo SSH: salva imagem+mascara a cada 1 s e nos eventos

Teclas (com janela): q sair | i iniciar/reiniciar | p parar | f salvar quadro em dados/capturas/
"""

import argparse
import copy
import json
import os
import signal
import sys
import time

import cv2

from robocar import bateria, configuracao, controle, desenho, experimento, protocolo
from robocar.camera import Camera
from robocar.leds import FALHAS_APAGA_LUZ, LedsRobo
from robocar.registro import FotosDebug, GravadorVideo, LogCSV, QuadrosDaCorrida
from robocar import autocal as autocal_mod
from robocar.visao import DetectorLinha

AUTO = "auto"


def argumentos(argv=None):
    ap = argparse.ArgumentParser(description="Seguidor de linha - Robocar Blitz (Jetson Nano)")
    ap.add_argument("--config", help="arquivo de configuracao (padrao: config/config.json)")
    ap.add_argument("--fonte", help="csi | indice da webcam | arquivo de video")
    ap.add_argument("--esp32", help="porta serial da ESP32, ex.: /dev/ttyUSB0")
    ap.add_argument("--sem-leds", action="store_true", help="nao mexe na luz da camera nem no LED codigo-rodando")
    ap.add_argument("--sem-janela", action="store_true", help="nao abre janelas (uso no carro)")
    ap.add_argument("--limiar-fixo", type=float, help="ignora a calibracao e usa este limiar (0-255)")
    ap.add_argument("--gravar", nargs="?", const=AUTO, help="grava os quadros (.avi); padrao em dados/gravacoes/")
    ap.add_argument("--log", nargs="?", const=AUTO, help="log CSV por quadro; padrao em dados/logs/")
    ap.add_argument("--fotos", nargs="?", type=float, const=2.0, metavar="SEG",
                    help="sem janela (SSH): salva imagem+mascara a cada SEG s (padrao 2) e nos eventos "
                         "(largada, linha sumiu, parou) em dados/capturas/<data>/")
    ap.add_argument("--armar", action="store_true",
                    help="arma a ESP32 sem o botao (SOMENTE bancada, com as rodas suspensas)")
    ap.add_argument("--mostrar-config", action="store_true", help="mostra os parametros efetivos e sai")
    ap.add_argument("--ajuste", action="append", default=[], metavar="SECAO.CHAVE=VALOR",
                    help="muda um parametro so nesta execucao, ex.: --ajuste controle.v_max=0.5 (pode repetir)")
    ap.add_argument("--uma-largada", action="store_true",
                    help="D-096: termina o programa quando a 1a largada acaba (parou/desarmou): make competicao")
    ap.add_argument("--tomada1", action="append", default=[], metavar="SECAO.CHAVE=VALOR",
                    help="D-094: vale so na 1a largada (tomada 1); da 2a em diante, o config sem isso (pode repetir)")
    ap.add_argument("--experimento", metavar="NOME",
                    help="D-108: testes controlados (config/experimentos/NOME.json): sorteia a condicao de cada largada "
                         "e guarda tudo em dados/experimentos/NOME/ (use make teste TESTE=NOME)")
    args = ap.parse_args(argv)
    if args.experimento:
        if not args.esp32 or not args.sem_janela:
            ap.error("--experimento precisa de --esp32 e --sem-janela")
        if (args.armar or args.ajuste or args.tomada1 or args.uma_largada or args.fonte or args.log or args.gravar
                or args.fotos is not None or args.limiar_fixo is not None):
            ap.error("--experimento nao aceita --armar, --ajuste, --log, --fotos etc.: tudo vem do arquivo do teste")
    return args


def carregar(args):
    ajustes = {}
    if args.limiar_fixo is not None:
        ajustes["visao"] = {"limiar_modo": "fixo", "limiar_fixo": args.limiar_fixo}
    if args.esp32:
        ajustes["esp32"] = {"porta": args.esp32}
    if args.sem_janela:
        ajustes["exibicao"] = {"janela": False}
    ler_ajustes(args.ajuste, ajustes, "--ajuste")
    try:
        cfg = configuracao.carregar_config(args.config, ajustes)
        cfg1 = None
        if args.tomada1:
            cfg1 = configuracao.carregar_config(args.config, ler_ajustes(args.tomada1, copy.deepcopy(ajustes),
                                                                          "--tomada1"))
    except configuracao.ErroConfiguracao as e:
        raise SystemExit("ERRO de configuracao: %s" % e)
    for item in args.ajuste:
        print("Ajuste so nesta execucao:", item)
    for item in args.tomada1:
        print("So na tomada 1 (1a largada):", item)
    calib = None if args.limiar_fixo is not None else configuracao.carregar_calibracao()
    return cfg, calib, cfg1


def ler_ajustes(lista, ajustes, opcao="--ajuste"):
    """["controle.v_max=0.5", ...] -> ajustes {"controle": {"v_max": 0.5}} (acrescenta em ajustes)."""
    for item in lista:
        secao_chave, _, valor = item.partition("=")
        secao, _, chave = secao_chave.partition(".")
        if not (secao and chave and valor):
            raise SystemExit("ERRO: %s espera SECAO.CHAVE=VALOR, ex.: %s controle.v_max=0.5" % (opcao, opcao))
        try:
            valor = json.loads(valor)
        except ValueError:
            pass                                    # texto (ex.: limiar_modo=local)
        ajustes.setdefault(secao, {})[chave] = valor
    return ajustes


def config_da_largada(cfg, cfg1, largada):
    """D-094: a 1a largada usa a tomada 1 (se houver); da 2a em diante, o config normal."""
    return cfg1 if (cfg1 is not None and largada <= 1) else cfg


def fmt(x):
    return "--" if x is None else "%.3f" % x


def desligar_jetson():
    """Shutdown pedido pelo botao da ESP32 (segurado 3 s). Precisa da regra do sudo do 'make servico'."""
    import subprocess
    try:
        r = subprocess.call(["sudo", "-n", "/sbin/shutdown", "-h", "now"])
    except OSError as e:
        r = e
    if r != 0:
        print("ERRO: nao consegui desligar (%s). Rode 'make servico' (libera o shutdown sem senha) "
              "ou desligue com: sudo shutdown -h now" % r)
        return 1
    return 0


def textos_debug(direcao, erro, det, ctrl, info, esq, dir_, fps, proc_ms):
    return [
        ("Direcao: %s" % direcao, desenho.VERMELHO if erro is None else desenho.VERDE),
        ("Erro: %s  longe: %s%s" % (fmt(erro), fmt(det["erro_longe"]),
                                    "  antecipa: %s" % fmt(det["antecipa"]) if det.get("antecipa") is not None else ""),
         desenho.AMARELO),
        ("%s  v=%.2f  E=%+.2f D=%+.2f" % (ctrl.estado, info["v"], esq, dir_), desenho.BRANCO),
        ("%.0f fps  proc %.1f ms  limiar %.0f%s%s" % (
            fps, proc_ms, det["limiar"], "  CRUZAMENTO" if det["cruzamento"] else "",
            "  LENTA x%.2f" % ctrl.fator_quadro() if ctrl.fator_quadro() < 0.95 else ""), desenho.AMARELO),
    ]


def pode_desligar_sem_senha():
    """A regra do sudo do 'make preparar-jetson' esta instalada? (sudo -n -l nao pede senha)"""
    import subprocess
    try:
        with open(os.devnull, "w") as nada:
            return subprocess.call(["sudo", "-n", "-l", "/sbin/shutdown", "-h", "now"],
                                   stdout=nada, stderr=nada) == 0
    except OSError:
        return False


class SessaoTeste(object):
    """D-108: liga o laco principal ao experimento.Experimento. A cada corrida: controlador, log e quadros proprios."""

    def __init__(self, nome, porta):
        self.exp = experimento.Experimento(nome, ajustes={"esp32": {"porta": porta}, "exibicao": {"janela": False}},
                                           versao=experimento.versao_do_codigo(configuracao.PASTA_REPO))
        self.pasta = os.path.join(self.exp.pasta, "corridas")
        if not os.path.isdir(self.pasta):
            os.makedirs(self.pasta)
        self.quadros = QuadrosDaCorrida()
        self.log = self.cad = self.cfg = self.parada = self.nome = None
        self.andando = False

    def preparar(self):
        """Controlador novo da proxima corrida (ou None se a agenda acabou). Nao diz qual e a condicao."""
        p = self.exp.proxima()
        self.parada = None
        print(">>> " + self.exp.andamento())
        if p is None:
            self.log, self.cad = None, experimento.Cadenciador(0.0)
            return None
        self.cfg = self.exp.cfgs[p["condicao"]]
        self.cad = experimento.Cadenciador(self.cfg["experimento"]["cadencia_hz"])
        self.nome = os.path.join(self.pasta, "L%03d" % p["largada"])
        self.log = LogCSV(self.nome + ".csv")
        return controle.Controlador(self.cfg["controle"], self.cfg["parada"])

    def largar(self, t, detector, tel, branco_preto):
        ev = self.exp.largar(t, vbat=tel["vbat"], razao=round(detector.razao, 4), versao=self.exp.versao,
                             branco=round(branco_preto[0], 1), preto=round(branco_preto[1], 1))
        self.andando = ev is not None
        return ev

    def encerrar(self, t, dist_cm, tel, reiniciou):
        """Depois de desarmar (robo ja parado): grava o resultado, o log e os quadros."""
        motivo, dist, t_fim = self.parada or ("botao", dist_cm, t)
        falha = self.parada is None and (reiniciou or tel is None or tel["estado"] != protocolo.PRONTO)
        status = self.exp.encerrar(t_fim, "ESP32 desarmou" if falha else motivo, dist, botao=self.parada is None,
                                   falha=falha)
        self.andando = False
        self.log.fechar()
        self.quadros.salvar(self.nome + ".avi", 60)
        return status

    def fechar(self):
        if self.log:
            self.log.fechar()
        if self.andando:                        # programa parado no meio: a corrida se repete, mas os dados ficam
            self.quadros.salvar(self.nome + ".avi", 60)
        self.quadros.esperar()


def salvar_quadro(cinza, n):
    caminho = configuracao.arquivo_de_dados("capturas", "png", time.strftime("%Y%m%d_%H%M%S_") + str(n))
    cv2.imwrite(caminho, cinza)
    print("Quadro salvo:", caminho)


def main():
    args = argumentos()
    teste = None
    try:
        cfg, calib, cfg1 = carregar(args)
        if args.experimento:
            def terminar(*_):
                raise KeyboardInterrupt
            signal.signal(signal.SIGTERM, terminar)     # make teste-parar (em segundo plano o Ctrl+C e ignorado)
            teste = SessaoTeste(args.experimento, args.esp32)
            cfg = teste.exp.config_da_proxima() or cfg
    except (configuracao.ErroConfiguracao, experimento.ErroExperimento) as e:
        print("ERRO de configuracao:", e)
        return 2
    if args.mostrar_config:
        print(json.dumps(cfg, indent=2, ensure_ascii=False))
        return 0
    if calib:
        print("Calibracao: branco=%.1f preto=%.1f limiar=%.1f (%s)" % (
            calib["branco"], calib["preto"], calib["limiar"], calib.get("data", "")))
    elif cfg["visao"]["limiar_modo"] == "adaptativo":
        print("AVISO: sem config/calibracao.json - rode calibrar.py. Usando razao padrao.")

    cfg["camera"], texto_cam = configuracao.camera_com_calibracao(cfg["camera"], calib)
    if texto_cam:
        print("Camera:", texto_cam)

    leds = LedsRobo(ativo=not args.sem_leds)
    leds.luz(True)          # antes de abrir a camera: a exposicao automatica ja converge com a luz acesa
    try:
        cam = Camera(cfg["camera"], args.fonte)
    except Exception:
        leds.apagar()
        raise
    print("Fonte:", cam.descricao)
    alinhamento = configuracao.carregar_alinhamento()
    if alinhamento:
        print("Camera alinhada (make alinhar, %s): centro das faixas %s" % (
            alinhamento.get("data", "?"), ", ".join("%.3f" % c for c in alinhamento["centro_faixas_frac"])))
    largada = 0
    cfg_atual = config_da_largada(cfg, cfg1, 1)     # o que vale na proxima largada (D-094)
    detector = DetectorLinha(cfg_atual["visao"], calib, alinhamento)
    if detector.razao != detector.razao_calibrada:
        print("AVISO: calibracao com contraste baixo (razao %.2f); usando %.2f. Melhore a pista/luz e recalibre."
              % (detector.razao_calibrada, detector.razao))
    ctrl = controle.Controlador(cfg_atual["controle"], cfg_atual["parada"])
    if teste:
        ctrl = teste.preparar() or ctrl
    if cfg1 is not None:
        print(">>> DUAS TOMADAS: 1a largada = TOMADA 1 (--tomada1); da 2a em diante = TOMADA 2 (config normal)")
    freio = controle.FreioFinal(cfg["parada"]["freio_s"])
    margem = cfg["controle"]["margem_centro"]
    ganho_rotulo = cfg["controle"]["kp"] + cfg["controle"]["k_frente"]   # u de uma linha deslocada "margem"
    janela = cfg["exibicao"]["janela"]
    a_cada = max(1, int(cfg["exibicao"]["a_cada_n_frames"]))
    periodo_print = 1.0 / max(0.1, cfg["exibicao"]["imprimir_hz"])

    link = None
    if cfg["esp32"]["porta"]:
        from robocar.esp32 import LinkESP32, abrir_porta
        link = LinkESP32(abrir_porta(cfg["esp32"]["porta"], cfg["esp32"]["baud"]), cfg["esp32"]["trocar_motores"])
        link.pedir_versao()
        if link.trocar_lados:
            print("esp32.trocar_motores = true: esquerda e direita trocadas pela Jetson (D-045).")
        print("ESP32 em %s - aperte o botao de largada para armar." % cfg["esp32"]["porta"])
        if not pode_desligar_sem_senha():
            print("AVISO: segurar a largada 3 s NAO vai desligar a Jetson (falta a regra do sudo). "
                  "Rode uma vez: make preparar-jetson")
    else:
        print("Sem ESP32: modo somente visao (comandos calculados, nao enviados).")
        ctrl.iniciar(time.time())

    gravador = None
    if args.gravar:
        destino = configuracao.arquivo_de_dados("gravacoes", "avi") if args.gravar == AUTO else args.gravar
        gravador = GravadorVideo(destino, cfg["camera"]["fps"])
        print("Gravando em", destino)
    log = None
    if args.log:
        destino = configuracao.arquivo_de_dados("logs", "csv") if args.log == AUTO else args.log
        log = LogCSV(destino)
        print("Log em", destino)

    fotos = None
    if args.fotos is not None:
        pasta = os.path.splitext(configuracao.arquivo_de_dados("capturas", "d"))[0]  # dados/capturas/<data_hora>
        fotos = FotosDebug(pasta, args.fotos)
        print("Fotos de depuracao em", pasta)

    armado_ant = False
    odometro = controle.Odometro(cfg["controle"]["pulsos_por_cm"])
    autocal = autocal_mod.CalibradorParado() if cfg["visao"].get("calibrar_parado") and link else None
    autocal_avisou = False
    box_cancelados_ant = 0
    armar_pendente = bool(link and args.armar)  # a ESP32 so arma depois de estar PRONTO
    estado_ant = estado_foto_ant = ctrl.estado
    n, fps, proc_ms, falhas = 0, 0.0, 0.0, 0
    t_ant = t_print = time.time()
    t_aviso_lenta = 0.0
    desligar = False
    saida = 0
    reinicios_ant = 0
    avisou_pronto = False
    t_abriu = time.time()
    vigia = bateria.VigiaBateria(cfg["bateria"]["desligar_jetson_s"])

    try:
        while True:
            ok, cinza = cam.ler()
            t = time.time()
            if not ok:
                if cam.eh_arquivo:
                    print("Fim do video.")
                    break
                falhas += 1
                leds.vivo(t, False)
                if falhas >= FALHAS_APAGA_LUZ:
                    leds.luz(False)     # luz apagada = camera sem quadros
                if falhas > 30:
                    print("ERRO: a camera parou de enviar quadros.")
                    saida = 3 if teste else 0       # o servico/teste.sh abre de novo
                    break
                continue
            falhas = 0
            leds.luz(True)
            if gravador:
                gravador.escrever(cinza)

            if autocal is not None and ctrl.estado == controle.AGUARDANDO:
                y0c = int(cinza.shape[0] * cfg["visao"]["inicio_roi"])
                roi_c = cinza[y0c:]
                if cfg["visao"].get("linha_clara"):
                    roi_c = 255 - roi_c
                nova = autocal.atualizar(t, roi_c)
                if nova:
                    razao_ant = detector.razao
                    detector.usar_calibracao(*nova)
                    if abs(detector.razao - razao_ant) > 0.02 or not autocal_avisou:
                        print("Calibrado parado: branco=%.0f preto=%.0f contraste=%.0f -> razao %.2f%s" % (
                            nova[0], nova[1], nova[0] - nova[1], detector.razao,
                            "  (contraste BAIXO: confira luz e pista)" if nova[0] - nova[1] < 50 else ""))
                        autocal_avisou = True

            t0 = time.time()
            det = detector.processar(cinza, sem_historico=ctrl.estado == controle.BUSCANDO)
            visao_ms = (time.time() - t0) * 1000.0
            espera = teste.cad.espera(time.time()) if teste else 0.0
            if espera > 0:
                time.sleep(espera)

            tel = None
            if link:
                link.ler()
                tel = link.telemetria
                if teste and t - max(link.t_telemetria, t_abriu) > 3.0:
                    # sem ninguem na tela, ficar aberto sem a ESP32 perde a sessao: sai e o servico/teste.sh abre de novo
                    print("ERRO: a ESP32 parou de responder (cabo USB?)")
                    saida = 3
                    break
                alerta = vigia.atualizar(t, tel)
                if alerta == "aviso":
                    print(">>> AVISO: bateria baixa (%s). Termine e carregue a bateria." % bateria.texto_bateria(tel))
                elif alerta == "desligar":
                    print(">>> BATERIA ESGOTADA: motores cortados ha %.0f s (%s). Desligando a Jetson para "
                          "proteger a LiPo; depois DESLIGUE A CHAVE." % (cfg["bateria"]["desligar_jetson_s"],
                                                                        bateria.texto_bateria(tel)))
                    desligar = True
                    break
                if tel and tel.get("desligar"):
                    print(">>> DESLIGAR: botao segurado com o robo parado. Desligando a Jetson...")
                    desligar = True
                    break
                if armar_pendente and tel and tel["estado"] == protocolo.PRONTO:
                    link.armar()
                    armar_pendente = False
                armado = bool(tel and tel["armado"])
                apertou = armado and not armado_ant
                if apertou and teste and not (autocal and autocal.recente(t) and det["erro"] is not None):
                    # o cabo sai longe da pista: a calibracao tem de ser a do lugar da largada. Nao conta como largada
                    print(">>> NAO LARGOU: a camera nao ve a linha ou ainda nao calibrou aqui. Ponha o robo na marca, "
                          "espere 3 s e aperte de novo")
                    link.parar()
                elif apertou and teste and not teste.largar(t, detector, tel, autocal.ultimo):
                    print(">>> TESTE COMPLETO: nao ha mais corridas; o robo nao anda")
                    link.parar()
                elif apertou:
                    reinicios_ant = link.reinicios
                    odometro.zerar(tel)
                    box_cancelados_ant = 0
                    freio.cancelar()
                    largada = teste.exp.atual["largada"] if teste else largada + 1
                    novo = config_da_largada(cfg, cfg1, largada)
                    if novo is not cfg_atual:                   # D-094: trocou de tomada
                        cfg_atual = novo
                        detector = DetectorLinha(cfg_atual["visao"], calib, alinhamento)
                        ctrl = controle.Controlador(cfg_atual["controle"], cfg_atual["parada"])
                    detector.resetar()
                    ctrl.iniciar(t)
                    print(">>> LARGADA %d%s" % (largada, "" if cfg1 is None else
                                                (" - TOMADA 1 (tudo ou nada)" if largada == 1 else " - TOMADA 2 (segura)")))
                elif armado_ant and not armado:
                    ctrl.aguardar()
                    print(">>> DESARMADO (%s)" % protocolo.NOMES_ESTADO.get(tel["estado"] if tel else -1, "?"))
                    if teste and teste.andando:
                        status = teste.encerrar(t, dist_cm, tel, link.reinicios != reinicios_ant)
                        print(">>> CORRIDA %s" % status.upper())
                        ctrl = teste.preparar() or controle.Controlador(cfg["controle"], cfg["parada"])
                        estado_ant = estado_foto_ant = ctrl.estado
                        freio.cancelar()
                    if args.uma_largada and largada >= 1:     # D-096: acabou a tomada 1; o make competicao segue
                        print(">>> FIM DA TOMADA 1: fechando este programa")
                        break
                armado_ant = armado

            dist_cm = odometro.atualizar(tel)
            if teste and teste.andando:
                teste.quadros.guardar(cinza)
                fim = teste.exp.deve_parar(t, dist_cm, ctrl.estado == controle.BUSCANDO)
                if fim and ctrl.estado != controle.PARADO:
                    ctrl.parar(fim)
            esq, dir_, info = ctrl.atualizar(det, t, dist_cm)
            if link:   # enviado sempre: mantem o link "vivo" na ESP32; PWM com a zona morta compensada
                link.enviar_motores(*controle.compensar_zona_morta(esq, dir_, cfg["controle"]["zona_morta"],
                                                                   cfg["controle"]["trim"]))
            if ctrl.box_cancelados != box_cancelados_ant:
                box_cancelados_ant = ctrl.box_cancelados
                print(">>> BOX FALSO: a linha continuou no centro; voltando a seguir")
            if ctrl.estado == controle.PARADO and estado_ant != controle.PARADO:
                print(">>> PARADO: %s%s" % (ctrl.motivo, "" if dist_cm is None else " (%.0f cm desde a largada)" % dist_cm))
                if teste and teste.andando:
                    teste.parada = (ctrl.motivo, dist_cm, t)
                freio.parou(t)          # zero armado = freio; desarma (roda solta) so depois de freio_s
            if link and freio.hora_de_desarmar(t):
                link.parar()
            estado_ant = ctrl.estado
            leds.vivo(t, ctrl.estado in (controle.SEGUINDO, controle.AVANCANDO, controle.BUSCANDO))
            proc_ms = 0.9 * proc_ms + 0.1 * (time.time() - t0) * 1000.0

            dt, t_ant = t - t_ant, t
            if dt > 0:
                fps = 0.9 * fps + 0.1 / dt if fps else 1.0 / dt
            n += 1

            erro = det["erro"]
            direcao = desenho.rotulo_direcao(erro, margem)
            if erro is not None and ctrl.estado == controle.SEGUINDO:
                # D-084 (fotos 0009/0011 das 17:55): o rotulo vinha so do ponto de perto ("RETO"/"ESQUERDA") com o robo
                # virando para a direita pelo de longe. Agora mostra para onde ele VIRA (u = perto + longe)
                direcao = desenho.rotulo_direcao(info.get("u", 0.0), margem * ganho_rotulo)
            if ctrl.no_box and ctrl.estado == controle.AVANCANDO:
                direcao = "BOX: RETO"
            elif erro is None and ctrl.estado == controle.AVANCANDO:
                direcao = "SEM LINHA: RETO"
            elif erro is None:
                direcao = "PROCURAR %s" % ("DIREITA" if ctrl.ultimo_lado > 0 else "ESQUERDA")

            if fotos:
                motivo = ctrl.estado.lower() if ctrl.estado != estado_foto_ant else None
                estado_foto_ant = ctrl.estado
                salvo = fotos.talvez_salvar(t, lambda: desenho.painel_debug(cinza, det, textos_debug(
                    direcao, erro, det, ctrl, info, esq, dir_, fps, proc_ms)), motivo,
                    periodica_agora=ctrl.estado not in (controle.AGUARDANDO, controle.PARADO))
                if salvo and motivo:
                    print("Foto (%s): %s" % (motivo, salvo))

            if n > 120 and ctrl.fator_quadro() < 0.9 and not teste and t - t_aviso_lenta >= 5.0:   # 21:30: "2325 fps" ao abrir
                # D-088 (21:13/21:19): 34-38 fps em vez de 60 com o robo parado; o robo ziguezagueava e perdia a linha
                t_aviso_lenta = t
                print(">>> AVISO: JETSON LENTA (%.0f fps, proc %.1f ms; normal 60 fps, 8 ms): velocidade e correcao "
                      "x%.2f. Feche outros programas (veja com top) ou reinicie a Jetson." % (
                          fps, proc_ms, ctrl.fator_quadro()))
            if teste:
                pronto = tel and tel["estado"] == protocolo.PRONTO
                if pronto and n > 120 and not avisou_pronto:
                    avisou_pronto = True
                    print(">>> PRONTO: camera e ESP32 OK (bateria %s). PODE TIRAR O CABO. O robo calibra sozinho na pista: "
                          "ponha na marca, espere 3 s e aperte o botao" % bateria.texto_bateria(tel))
                elif not avisou_pronto and t - t_print >= 5.0:
                    t_print = t
                    print("Ainda nao: ESP32 %s" % (
                        protocolo.NOMES_ESTADO.get(tel["estado"], "?") if tel else "sem resposta"))
            elif t - t_print >= periodo_print:
                t_print = t
                print("%-17s erro=%6s longe=%6s faixas=%d %s| %s v=%.2f E=%+.2f D=%+.2f | "
                      "%.0f fps proc=%.1f ms limiar=%.0f%s" % (
                          direcao, fmt(erro), fmt(det["erro_longe"]), det["n_validos"],
                          "CRUZ " if det["cruzamento"] else "", ctrl.estado, info["v"], esq, dir_,
                          fps, proc_ms, det["limiar"], " bat=%s" % bateria.texto_bateria(tel) if tel else ""))

            log_agora = (teste.log if teste.andando else None) if teste else log
            if log_agora:
                log_agora.escrever(t=t, proc_ms=proc_ms, erro=erro, erro_longe=det["erro_longe"],
                                   inclinacao=det["inclinacao"], n_validos=det["n_validos"],
                                   cruzamento=det["cruzamento"], marca=det["marca"], limiar=det["limiar"],
                                   estado=ctrl.estado, v=info["v"], u=info["u"], esq=esq, dir=dir_,
                                   vbat=tel["vbat"] if tel else None, enc_e=tel["enc_e"] if tel else None,
                                   enc_d=tel["enc_d"] if tel else None,
                                   estado_esp32=tel["estado"] if tel else None, box=det["box"], dist_cm=dist_cm,
                                   destravar=info.get("destravar"), box_centro=det.get("box_centro"),
                                   box_cheio=det.get("box_cheio"), reta=ctrl.reta,
                                   cruz_continua=det.get("cruzamento_continua"), antecipa=det.get("antecipa"),
                                   antecipa_v=info.get("antecipa_v"), dist_pista=ctrl.dist,
                                   topo_livre=info.get("topo_livre"), topo_zona=info.get("topo_zona"),
                                   fator_quadro=info.get("fator_quadro"), sev=info.get("sev"), u_p=info.get("u_p"),
                                   u_d=info.get("u_d"), u_i=info.get("u_i"), u_f=info.get("u_f"),
                                   ultimo_lado=ctrl.ultimo_lado, busca_invertida=ctrl.busca_invertida,
                                   visao_ms=visao_ms, espera_ms=espera * 1000.0)

            if janela and n % a_cada == 0:
                textos = textos_debug(direcao, erro, det, ctrl, info, esq, dir_, fps, proc_ms)
                cv2.imshow("Seguidor de Linha", desenho.imagem_debug(cinza, det, textos))
                cv2.imshow("Mascara - Linha Preta", desenho.mascara_ampliada(det["mascara"]))
                tecla = cv2.waitKey(1) & 0xFF
                if tecla == ord("q"):
                    break
                elif tecla == ord("i"):
                    detector.resetar()
                    ctrl.iniciar(time.time())
                elif tecla == ord("p"):
                    ctrl.parar("tecla p")
                elif tecla == ord("f"):
                    salvar_quadro(cinza, n)
    except KeyboardInterrupt:
        print("\nInterrompido pelo usuario.")
    finally:
        leds.apagar()
        if link:
            link.fechar()
        cam.liberar()
        if gravador:
            gravador.fechar()
        if log:
            log.fechar()
        if teste:
            teste.fechar()
        if janela:
            cv2.destroyAllWindows()
    if desligar:
        return desligar_jetson()
    return saida


if __name__ == "__main__":
    sys.exit(main())
