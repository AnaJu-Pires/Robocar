"""Calibracao das distancias a partir do EIXO das rodas (chassi novo). Nao move os motores. D-050.

Pelo SSH (sem monitor):  make distancias
  1. Robo parado no chao claro, sem a linha embaixo da camera.
  2. Coloque uma fita preta ATRAVESSADA (de lado a lado) a frente do robo.
  3. Meca do EIXO das rodas (centro da roda) ate o MEIO da fita, em cm, e digite. Repita em 4 a 6 distancias,
     da mais perto em que a fita ainda aparece inteira ate ~45 cm. Enter vazio termina.
  O programa mostra a distancia cega (onde a linha some embaixo), o alcance de cada faixa da visao e sugere
  controle.avanco_cm e controle.box_cm para o config.json. Uma foto com as marcas vai para dados/capturas/.

Opcoes: --comprimento 24.6 --traseira 9.5 --box 27   (cm; sem elas, o programa pergunta)
"""

import argparse
import sys
import threading
import time

import cv2
import numpy as np

from robocar import configuracao, distancias
from robocar.camera import Camera
from robocar.leds import LedsRobo
from robocar.visao import DetectorLinha


class Leitor(object):
    """Le a camera sem parar numa thread (enquanto o programa espera o teclado) e guarda o quadro mais novo."""

    def __init__(self, cam):
        self.cam = cam
        self.quadro = None
        self.n = 0
        self._fim = False
        self._lock = threading.Lock()
        self._t = threading.Thread(target=self._rodar)
        self._t.daemon = True
        self._t.start()

    def _rodar(self):
        while not self._fim:
            ok, cinza = self.cam.ler()
            if ok:
                with self._lock:
                    self.quadro, self.n = cinza, self.n + 1
            else:
                time.sleep(0.01)

    def quadros_novos(self, quantos, espera_max_s=3.0):
        saida, ultimo, fim = [], None, time.time() + espera_max_s
        while len(saida) < quantos and time.time() < fim:
            with self._lock:
                q, n = self.quadro, self.n
            if q is not None and n != ultimo:
                saida.append(q.copy())
                ultimo = n
            time.sleep(0.005)
        return saida

    def parar(self):
        self._fim = True
        self._t.join(1.0)


def pedir_numero(texto, padrao=None):
    while True:
        r = input(texto).strip().replace(",", ".")
        if not r and padrao is not None:
            return padrao
        try:
            return float(r)
        except ValueError:
            print("  numero invalido (ex.: 24.6)")


def medir(leitor, detector):
    """y da fita (mediana de 10 quadros), espessura em linhas da imagem e se a visao chamaria de 'box'."""
    ys, boxes, ultimo = [], [], None
    for q in leitor.quadros_novos(10):
        y0 = int(q.shape[0] * 0.3)       # acima disso e parede/rodape, nao chao
        mascara = distancias.mascara_escuro(q[y0:])
        y = distancias.linha_atravessada(mascara)
        if y is not None:
            ys.append(y0 + y)
        detector.resetar()
        boxes.append(bool(detector.processar(q)["box"]))
        ultimo = q
    if len(ys) < 5:
        return None, None, ultimo
    return float(np.median(ys)), sum(boxes) >= len(boxes) // 2 + 1, ultimo


def main(argv=None):
    ap = argparse.ArgumentParser(description="Distancias a partir do eixo (chassi novo) - Robocar Blitz")
    ap.add_argument("--fonte", help="csi (padrao), indice de webcam ou video")
    ap.add_argument("--comprimento", type=float, help="comprimento total do robo (cm)")
    ap.add_argument("--traseira", type=float, help="do eixo das rodas ate o ponto mais de tras do robo (cm)")
    ap.add_argument("--box", type=float, help="comprimento do box no sentido em que o robo entra (cm)")
    args = ap.parse_args(argv)

    cfg = configuracao.carregar_config()
    calib = configuracao.carregar_calibracao()
    cfg_cam, texto_cam = configuracao.camera_com_calibracao(cfg["camera"], calib)
    print(texto_cam)
    print("Este programa NAO mexe nos motores.")
    comprimento = args.comprimento or pedir_numero("Comprimento total do robo (cm): ")
    traseira = args.traseira or pedir_numero("Do EIXO das rodas ate o ponto mais de TRAS do robo (cm): ")
    box = args.box or pedir_numero("Comprimento do box no sentido da entrada (cm) [Enter = 27]: ", 27.0)

    leds = LedsRobo()
    leds.luz(True)                       # mesma luz da corrida
    cam = Camera(cfg_cam, args.fonte)
    leitor = Leitor(cam)
    detector = DetectorLinha(cfg["visao"], calib)
    pontos, imagem = [], None
    try:
        time.sleep(1.5)                  # exposicao estabilizar
        print("\nColoque a fita ATRAVESSADA a frente do robo (sem outra fita embaixo da camera).")
        print("Meca do EIXO (centro da roda) ate o MEIO da fita. Comece pela posicao mais perto em que ela")
        print("aparece inteira e va afastando (4 a 6 posicoes, ate ~45 cm). Enter vazio = terminar.\n")
        while True:
            r = input("Distancia do eixo ao meio da fita (cm), ou Enter para terminar: ").strip().replace(",", ".")
            if not r:
                break
            try:
                d = float(r)
            except ValueError:
                print("  numero invalido")
                continue
            y, box_visto, imagem = medir(leitor, detector)
            if y is None:
                print("  fita NAO encontrada: ela esta inteira na imagem, de lado a lado? (a luz esta acesa?)")
                continue
            pontos.append((y, d))
            print("  %.1f cm -> linha %.1f da imagem (de %d)%s" % (
                d, y, imagem.shape[0], "  [a visao chamaria isto de ENTRADA DO BOX]" if box_visto else ""))
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        leitor.parar()
        cam.liberar()
        leds.apagar()

    if len(pontos) < 3:
        print("Poucos pontos (%d): meca pelo menos 3 posicoes." % len(pontos))
        return 1
    H = imagem.shape[0]
    modelo = distancias.ajustar(pontos, H)
    print("\nAjuste: erro medio %.1f cm nos %d pontos" % (modelo.residuo_cm, len(pontos)))
    for y, d in sorted(pontos):
        print("  linha %5.1f: medido %5.1f cm, modelo %5.1f cm" % (y, d, modelo.distancia(y)))
    if modelo.residuo_cm > 1.5:
        print("AVISO: pontos espalhados (> 1,5 cm). Confira as medidas e se a fita estava reta e atravessada.")

    cv = cfg["visao"]
    lista = distancias.faixas(H, cv["inicio_roi"], cv["n_faixas"])
    d_cega = modelo.distancia(H - 0.5)
    print("\nDistancia cega (a linha some pela borda de baixo): %.1f cm do eixo" % d_cega)
    for i, ya, yb, yc in lista:
        print("  faixa %d: %.1f a %.1f cm (centro %.1f cm)" % (i, modelo.distancia(yb), modelo.distancia(ya),
                                                              modelo.distancia(yc)))
    # o box e reconhecido quando a borda entra inteira na faixa box_faixa_max (pelo topo dela)
    i_box = min(int(cv["box_faixa_max"]), len(lista) - 1)
    d_gatilho = modelo.distancia(lista[i_box][1] + 6)
    s = distancias.sugestoes(d_cega, d_gatilho, comprimento, traseira, box)
    print("Entrada do box reconhecida a ~%.1f cm do eixo (topo da faixa %d)" % (d_gatilho, i_box))
    print("\nRobo de %.1f cm num box de %.1f cm: %.1f cm de folga atras e na frente; eixo a %.1f cm da borda"
          % (comprimento, box, s["folga_cm"], s["eixo_dentro_cm"]))
    if s["folga_cm"] < 0:
        print("AVISO: o robo e MAIOR que o box.")
    print("\nSugestao para o config.json, dentro de \"controle\" (confira na pista e ajuste pela medida):")
    print('    "avanco_cm": %.1f,' % s["avanco_cm"])
    print('    "box_cm": %.1f,' % s["box_cm"])

    for y, d in pontos:
        cv2.line(imagem, (0, int(round(y))), (imagem.shape[1] - 1, int(round(y))), 255, 1)
        cv2.putText(imagem, "%.0f cm" % d, (4, max(10, int(y) - 3)), cv2.FONT_HERSHEY_SIMPLEX, 0.35, 255, 1)
    destino = configuracao.arquivo_de_dados("capturas", "png", time.strftime("distancias_%Y%m%d_%H%M%S"))
    cv2.imwrite(destino, imagem)
    print("\nFoto (ultima posicao, com as marcas): %s" % destino)
    return 0


if __name__ == "__main__":
    sys.exit(main())
