"""Alinhamento da camera (camera um pouco torta). Nao move os motores. D-054.

Pelo SSH:  make alinhar
  1. Robo no chao, SOBRE uma fita reta de ~50 cm: a fita passando exatamente no meio entre as rodas e o robo
     reto em relacao a ela (alinhe com uma regua encostada nas duas rodas, de um lado e do outro).
  2. O programa le ~2 s de imagens e anota onde a linha aparece em cada faixa. Com a camera reta, seria o
     meio da imagem; a diferenca e o quanto ela esta torta. Grava jetson/config/alinhamento.json e o
     seguir_linha.py passa a medir o erro a partir desse "meio".
  make alinhar OPCOES="--desfazer"   apaga o alinhamento (volta ao meio da imagem)
"""

import argparse
import os
import sys
import time

import numpy as np

from robocar import configuracao
from robocar.camera import Camera
from robocar.leds import LedsRobo
from robocar.visao import OK, DetectorLinha

LIMITE_AVISO = 0.15   # deslocamento (fracao da meia-largura) a partir do qual vale endireitar a camera na mao


def medir_centros(quadros, detector, n_faixas, min_frac=0.7):
    """Mediana de x da linha em cada faixa (em fracao da largura), ou None se a linha falhou em alguma faixa."""
    xs = [[] for _ in range(n_faixas)]
    largura = None
    for q in quadros:
        largura = q.shape[1]
        det = detector.processar(q)
        for i, (x, _, _, estado) in enumerate(det["pontos"]):
            if estado == OK and x is not None:
                xs[i].append(x)
    if not quadros or any(len(v) < min_frac * len(quadros) for v in xs):
        return None
    return [float(np.median(v)) / largura for v in xs]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Alinhamento da camera - Robocar Blitz")
    ap.add_argument("--fonte", help="csi (padrao), indice de webcam ou video")
    ap.add_argument("--quadros", type=int, default=120)
    ap.add_argument("--desfazer", action="store_true", help="apaga o alinhamento salvo")
    args = ap.parse_args(argv)

    if args.desfazer:
        if os.path.exists(configuracao.ARQ_ALINHAMENTO):
            os.remove(configuracao.ARQ_ALINHAMENTO)
            print("Alinhamento apagado: o erro volta a ser medido a partir do meio da imagem.")
        else:
            print("Nao havia alinhamento salvo.")
        return 0

    cfg = configuracao.carregar_config()
    calib = configuracao.carregar_calibracao()
    cfg_cam, texto_cam = configuracao.camera_com_calibracao(cfg["camera"], calib)
    print(texto_cam)
    print("Este programa NAO mexe nos motores. Robo sobre a fita reta, centrado e alinhado.")
    leds = LedsRobo()
    leds.luz(True)
    cam = Camera(cfg_cam, args.fonte)
    detector = DetectorLinha(cfg["visao"], calib)       # sem alinhamento: mede a partir do meio da imagem
    quadros = []
    try:
        fim_espera = time.time() + 1.5                   # exposicao estabilizar (camera ao vivo)
        while not cam.eh_arquivo and time.time() < fim_espera:
            cam.ler()
        while len(quadros) < args.quadros:
            ok, cinza = cam.ler()
            if ok:
                quadros.append(cinza)
            elif cam.eh_arquivo:
                break
    finally:
        cam.liberar()
        leds.apagar()

    centros = medir_centros(quadros, detector, int(cfg["visao"]["n_faixas"]))
    if centros is None:
        print("ERRO: a linha nao apareceu em todas as faixas. Confira se o robo esta sobre a fita, com a luz acesa.")
        return 1
    print("\nOnde a linha aparece em cada faixa (0 = a de baixo); o meio da imagem e 0,500:")
    for i, c in enumerate(centros):
        print("  faixa %d: %.3f  (desvio %+.2f)" % (i, c, (c - 0.5) * 2))
    pior = max(abs(c - 0.5) * 2 for c in centros)
    if pior > LIMITE_AVISO:
        print("AVISO: desvio grande (%.2f). Vale endireitar a camera na mao e rodar de novo; o software corrige,"
              " mas a camera torta tambem tira parte da visao de um dos lados." % pior)
    dados = configuracao.salvar_alinhamento(centros)
    print("\nSalvo em %s. O make carro passa a usar (aparece 'Camera alinhada' no inicio)." %
          configuracao.ARQ_ALINHAMENTO)
    print(dados)
    return 0


if __name__ == "__main__":
    sys.exit(main())
