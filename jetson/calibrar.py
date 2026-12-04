"""Calibracao de preto e branco (antigo peb.py; original preservado em legado/peb.py).

Mantido do original: mediana da intensidade de uma regiao; teclas B (branco), P (preto),
R (recalibrar), Q (sair); limiar = media entre branco e preto; indicacao BRANCO/PRETO.

Acrescentado:
  S  salva em config/calibracao.json (lido automaticamente pelo seguir_linha.py)
  A  calibracao automatica (Otsu) com linha e fundo visiveis no retangulo
  C  alterna a regiao: "inferior" (a mesma do seguidor - recomendado) ou "central" (original)
  E  troca a exposicao (auto, 1, 2, 3, 4, 6, 8 ms) e G o ganho (auto, 1, 2, 4, 8): reabre a camera
     e mostra o contraste AO VIVO; a exposicao e o ganho vao junto para a calibracao.json e o
     seguir_linha.py passa a usar os mesmos (o config.json tem prioridade, se definir)
  janela de mascara com o limiar atual e aviso de contraste baixo

Uso: python3 calibrar.py [--fonte csi|0|video.avi]
     python3 calibrar.py --auto     # sem janela (SSH): Otsu em varios quadros, salva e grava uma foto
"""

import argparse
import sys
import time

import cv2
import numpy as np

from robocar import configuracao
from robocar.camera import Camera
from robocar.leds import LedsRobo

SEPARACAO_MIN = 25.0   # abaixo disso o Otsu nao achou linha, so ruido do chao
CONTRASTE_MIN = 60.0   # abaixo disso a linha se confunde com o chao (22/11/2026: 106/66 falhou)
ESCALA = 2
EXPOSICOES_NS = [None, 1000000, 2000000, 3000000, 4000000, 6000000, 8000000]   # None = automatica
GANHOS = [None, 1, 2, 4, 8]                                                     # None = automatico


def texto_exposicao(exposicao_ns, ganho):
    return "exposicao %s  ganho %s" % ("auto" if not exposicao_ns else "%.0f ms" % (exposicao_ns / 1e6),
                                       "auto" if not ganho else ganho)


def proximo(lista, atual):
    """Proximo valor da lista (circular); se 'atual' nao esta na lista, volta para o primeiro."""
    return lista[(lista.index(atual) + 1) % len(lista)] if atual in lista else lista[0]


def regiao(cinza, modo, inicio_roi):
    H, W = cinza.shape[:2]
    if modo == "central":
        lado = int(min(H, W) * 0.45)  # equivale ao quadrado 250x250 do original em 960x540
        x1, y1 = W // 2 - lado // 2, H // 2 - lado // 2
        return x1, y1, x1 + lado, y1 + lado
    return 0, int(H * inicio_roi), W, H


def calibrar_otsu(pixels):
    """Separa fundo e linha automaticamente. Retorna (branco, preto) ou None."""
    t, _ = cv2.threshold(pixels, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    claros, escuros = pixels[pixels > t], pixels[pixels <= t]
    if claros.size < 0.05 * pixels.size or escuros.size < 0.01 * pixels.size:
        return None  # nao ha linha E fundo suficientes na regiao
    branco, preto = float(np.median(claros)), float(np.median(escuros))
    if branco - preto < SEPARACAO_MIN:
        return None  # so chao (ou so linha): o Otsu dividiu o proprio ruido em "claro" e "escuro"
    return branco, preto


def calibrar_quadros(rois, min_validos=0.5):
    """Otsu em varios quadros (mediana dos resultados). Retorna (branco, preto, n_validos) ou None."""
    resultados = [r for r in (calibrar_otsu(roi) for roi in rois) if r is not None]
    if not rois or len(resultados) < min_validos * len(rois):
        return None
    return (float(np.median([r[0] for r in resultados])), float(np.median([r[1] for r in resultados])),
            len(resultados))


def calibrar_automatico(cam, cfg, cfg_cam=None, quadros=30, descartar=30):
    """Modo --auto (sem janela): espera a exposicao estabilizar, calibra e salva uma foto em dados/capturas/."""
    rois, ultimo = [], None
    for i in range(descartar + quadros):
        ok, cinza = cam.ler()
        if ok and cfg["visao"].get("linha_clara"):
            cinza = 255 - cinza     # linha branca em fundo preto (05/12): calibra a imagem que a visao usa
        if not ok:
            print("ERRO: Nao foi possivel receber o frame.")
            return 1
        if i >= descartar:
            ret = regiao(cinza, "inferior", cfg["visao"]["inicio_roi"])
            rois.append(cinza[ret[1]:ret[3], ret[0]:ret[2]])
            ultimo = cinza
    r = calibrar_quadros(rois)
    foto = configuracao.arquivo_de_dados("capturas", "png", time.strftime("calibracao_%Y%m%d_%H%M%S"))
    if r is None:
        cv2.imwrite(foto, ultimo)
        print("Automatico falhou: a LINHA e o CHAO precisam aparecer na parte de baixo da imagem. Foto: %s" % foto)
        return 1
    branco, preto, n = r
    cfg_cam = cfg_cam or cfg["camera"]
    dados = configuracao.salvar_calibracao(branco, preto, extras={
        "regiao": "inferior", "camera": cam.descricao, "modo": "auto (%d quadros)" % n,
        "exposicao_ns": cfg_cam.get("exposicao_ns"), "ganho": cfg_cam.get("ganho")})
    _, mascara = cv2.threshold(ultimo, dados["limiar"], 255, cv2.THRESH_BINARY_INV)
    cv2.imwrite(foto, np.hstack([ultimo, mascara]))
    print("Salvo em %s: branco=%.1f preto=%.1f limiar=%.1f razao=%.2f" % (
        configuracao.ARQ_CALIBRACAO, branco, preto, dados["limiar"], dados["razao"]))
    print("Foto (imagem | mascara, linha em branco): %s" % foto)
    contraste = branco - preto
    if contraste < CONTRASTE_MIN:
        print("AVISO: contraste %.0f (bom: >= 80). Use fita preta fosca, chao branco e mais luz, e recalibre."
              % contraste)
    else:
        print("Contraste %.0f: OK." % contraste)
    return 0


def desenhar(cinza, ret, intensidade, branco, preto, modo, linhas_extra=()):
    frame = cv2.resize(cv2.cvtColor(cinza, cv2.COLOR_GRAY2BGR), None, fx=ESCALA, fy=ESCALA,
                       interpolation=cv2.INTER_NEAREST)
    altura, largura = frame.shape[:2]
    x1, y1, x2, y2 = [v * ESCALA for v in ret]
    cv2.rectangle(frame, (x1, y1), (x2 - 1, y2 - 1), (0, 255, 0), 2)

    def texto(t, y, cor, tam=0.6):
        cv2.putText(frame, t, (12, y), cv2.FONT_HERSHEY_SIMPLEX, tam, cor, 2)

    texto("Intensidade (mediana): %.1f   regiao: %s" % (intensidade, modo), 25, (0, 255, 255))
    if branco is not None:
        texto("Branco calibrado: %.1f" % branco, 50, (255, 255, 255))
    if preto is not None:
        texto("Preto calibrado: %.1f" % preto, 75, (200, 200, 200))
    if branco is not None and preto is not None:
        limiar, contraste = (branco + preto) / 2.0, branco - preto
        baixo = contraste < CONTRASTE_MIN
        texto("Limiar: %.1f  contraste: %.0f%s" % (limiar, contraste, "  (BAIXO!)" if baixo else ""),
              100, (0, 0, 255) if baixo else (0, 255, 255))
        resultado = "BRANCO" if intensidade >= limiar else "PRETO"
        cv2.putText(frame, resultado, (largura // 2 - 70, 140), cv2.FONT_HERSHEY_SIMPLEX, 1.2,
                    (255, 255, 255) if resultado == "BRANCO" else (0, 0, 255), 3)
    else:
        texto("Calibre: B = branco | P = preto | A = automatico", altura - 95, (0, 255, 255))
    for k, (t, cor) in enumerate(linhas_extra[:2]):       # rodape, acima da linha das teclas
        texto(t, altura - 65 + 25 * k, cor, 0.55)
    texto("Q sair | A auto | S salvar | E exposicao | G ganho | R | C regiao", altura - 15, (0, 255, 0), 0.5)
    return frame


def main():
    ap = argparse.ArgumentParser(description="Calibracao preto/branco - Robocar Blitz")
    ap.add_argument("--fonte")
    ap.add_argument("--auto", action="store_true",
                    help="sem janela: calibra sozinho (linha e chao visiveis embaixo) e salva")
    ap.add_argument("--esp32", help="com --auto: espera o BOTAO DE LARGADA da ESP32 nesta porta antes de calibrar "
                                    "(o robo nao anda): da tempo de tirar o cabo e por o robo na pista")
    args = ap.parse_args()

    cfg = configuracao.carregar_config()
    if args.auto and args.esp32:
        codigo = esperar_botao(cfg, args.esp32)
        if codigo:
            return codigo
    leds = LedsRobo()
    leds.luz(True)          # calibrar com a mesma luz da corrida (D-033)
    try:
        return calibrar(cfg, args)
    finally:
        leds.apagar()


def esperar_botao(cfg, porta, relogio=time.time, dormir=time.sleep, link=None):
    """05/12 (competicao): o cabo e o teclado saem antes de por o robo na pista. Espera o botao de largada da ESP32
    (mandando zero aos motores, como o make movimento) e DESARMA na hora: o robo nao anda. Retorna 0 ou um codigo."""
    import teste_movimento
    from robocar.esp32 import LinkESP32, abrir_porta
    if link is None:
        try:
            link = LinkESP32(abrir_porta(porta, cfg["esp32"]["baud"]), cfg["esp32"]["trocar_motores"])
        except Exception as e:
            print("ERRO ao abrir %s: %s" % (porta, e))
            return 2
    try:
        print(">>> Pode tirar o cabo. Ponha o robo NA PISTA, com a linha e o fundo embaixo da camera, tire as maos e "
              "APERTE O BOTAO DE LARGADA: ele NAO anda; calibra em ~3 s (deixe parado).")
        tel = teste_movimento._esperar_largada(link, False, relogio, dormir, print, espera_max_s=10.0)
        link.enviar_motores(0.0, 0.0)
        link.parar()                    # desarma: roda solta, nada se mexe
        if not isinstance(tel, dict):
            return tel
        print(">>> Botao! Calibrando (deixe o robo parado)...")
        return 0
    finally:
        link.fechar()


def calibrar(cfg, args):
    anterior = configuracao.carregar_calibracao()
    cfg_cam, texto_cam = configuracao.camera_com_calibracao(cfg["camera"], anterior)
    if texto_cam:
        print("Camera:", texto_cam)
    cam = Camera(cfg_cam, args.fonte)
    print("Fonte:", cam.descricao)
    if args.auto:
        try:
            return calibrar_automatico(cam, cfg, cfg_cam)
        finally:
            cam.liberar()
    branco = anterior["branco"] if anterior else None
    preto = anterior["preto"] if anterior else None
    if anterior:
        print("Calibracao anterior: branco=%.1f preto=%.1f" % (branco, preto))
    modo = "inferior"
    exposicao, ganho = cfg_cam.get("exposicao_ns"), cfg_cam.get("ganho")
    ao_vivo, n = None, 0

    while True:
        ok, cinza = cam.ler()
        if ok and cfg["visao"].get("linha_clara"):
            cinza = 255 - cinza     # linha branca em fundo preto (05/12): calibra a imagem que a visao usa
        if not ok:
            print("ERRO: Nao foi possivel receber o frame.")
            break
        n += 1
        ret = regiao(cinza, modo, cfg["visao"]["inicio_roi"])
        roi = cinza[ret[1]:ret[3], ret[0]:ret[2]]
        intensidade = float(np.median(roi))
        if n % 15 == 0:                     # contraste ao vivo (Otsu), para comparar exposicoes
            ao_vivo = calibrar_otsu(roi)
        extra = [("Camera: %s  (E/G trocam)" % texto_exposicao(exposicao, ganho), (255, 200, 0))]
        if ao_vivo:
            extra.append(("Ao vivo: branco %.0f  preto %.0f  contraste %.0f%s" % (
                ao_vivo[0], ao_vivo[1], ao_vivo[0] - ao_vivo[1],
                "  (BAIXO)" if ao_vivo[0] - ao_vivo[1] < CONTRASTE_MIN else "  (bom)"),
                (0, 0, 255) if ao_vivo[0] - ao_vivo[1] < CONTRASTE_MIN else (0, 255, 0)))
        else:
            extra.append(("Ao vivo: linha E chao precisam aparecer no retangulo", (0, 165, 255)))

        cv2.imshow("Deteccao Preto e Branco", desenhar(cinza, ret, intensidade, branco, preto, modo, extra))
        if branco is not None and preto is not None:
            _, mascara = cv2.threshold(cinza, (branco + preto) / 2.0, 255, cv2.THRESH_BINARY_INV)
            cv2.imshow("Mascara (linha = branco)", cv2.resize(mascara, None, fx=ESCALA, fy=ESCALA,
                                                              interpolation=cv2.INTER_NEAREST))
        tecla = cv2.waitKey(1) & 0xFF

        if tecla == ord("b"):
            branco = intensidade
            print("BRANCO calibrado: %.1f" % branco)
        elif tecla == ord("p"):
            preto = intensidade
            print("PRETO calibrado: %.1f" % preto)
        elif tecla == ord("a"):
            r = calibrar_otsu(roi)
            if r is None:
                print("Automatico falhou: deixe a LINHA e o FUNDO visiveis dentro do retangulo.")
            else:
                branco, preto = r
                print("AUTOMATICO: branco=%.1f preto=%.1f" % (branco, preto))
        elif tecla == ord("r"):
            branco = preto = None
            print("Calibracao apagada.")
        elif tecla == ord("c"):
            modo = "central" if modo == "inferior" else "inferior"
        elif tecla in (ord("e"), ord("g")) and cam.descricao.startswith("CSI"):
            if tecla == ord("e"):
                exposicao = proximo(EXPOSICOES_NS, exposicao)
            else:
                ganho = proximo(GANHOS, ganho)
            cam.liberar()
            cfg_cam = dict(cfg_cam, exposicao_ns=exposicao, ganho=ganho, trava_balanco_branco=bool(exposicao))
            cam = Camera(cfg_cam, args.fonte)
            ao_vivo, n = None, 0
            print("Camera: %s -> %s" % (texto_exposicao(exposicao, ganho), cam.descricao))
        elif tecla == ord("q"):
            break

        if tecla in (ord("b"), ord("p"), ord("a"), ord("s")) and branco is not None and preto is not None:
            try:
                dados = configuracao.salvar_calibracao(branco, preto, extras={
                    "regiao": modo, "camera": cam.descricao, "exposicao_ns": exposicao, "ganho": ganho})
                print("Salvo em %s: %s" % (configuracao.ARQ_CALIBRACAO, dados))
                if branco - preto < CONTRASTE_MIN:
                    print("AVISO: contraste baixo; melhore a iluminacao ou a exposicao da camera.")
            except ValueError as e:
                print("ERRO:", e, "- recalibre (tecla R).")

    cam.liberar()
    cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    sys.exit(main())
