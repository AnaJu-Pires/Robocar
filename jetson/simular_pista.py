#!/usr/bin/env python3
"""Simulador em malha fechada: a visao e o controle DE VERDADE (robocar.visao e robocar.controle) dirigindo um carro
virtual numa pista desenhada (jetson/pistas/*/pista.json).

A cada quadro (60 Hz): desenha o que a camera do carro veria (320x180, cinza), roda DetectorLinha.processar e
Controlador.atualizar, aplica os comandos nas rodas (tracao diferencial, rampa da ESP32, atraso e perda de rotacao
em carga) e anda. No fim grava a trajetoria por cima da pista e mostra o desvio da linha.

  python3 simular_pista.py                                  # pista do laboratorio, config atual
  python3 simular_pista.py --v-max 0.5 --video sim.mp4      # mais rapido e grava o que a camera viu
  python3 simular_pista.py --ajuste controle.kp=0.9         # testar um ganho sem mexer no config.json

Camera: olho de peixe equidistante com o campo vertical do modo 1280x720 (56 graus, estimado). O que NAO esta no
modelo (testar na pista de verdade): a distorcao exata da lente, reflexo, borrado, escorregamento do pneu e a latencia
real da Jetson (use --atraso-ms).
"""
import argparse
import json
import math
import os
import sys

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from robocar import configuracao, controle  # noqa: E402
from robocar.visao import DetectorLinha  # noqa: E402

PISTA_PADRAO = os.path.join(AQUI, 'pistas', 'lab_2026-11-30', 'pista.json')
W, H = 320, 180
BRANCO, PRETO, CHAO = 200.0, 40.0, 110.0
CALIB = {"branco": BRANCO, "preto": PRETO, "limiar": (BRANCO + PRETO) / 2, "razao": 0.6}

# carro (chassi v4, camera em 45 graus): medidas do modelo mecanica/chassi_v4
CAM_X, CAM_Z = 94.0, 114.0          # lente: 94 mm a frente do eixo das rodas, 114 mm de altura
VFOV = 56.0                         # campo vertical no modo 1280x720 (estimado)
BITOLA = 124.0                      # mm entre as rodas
V_POR_COMANDO = 1980.0              # mm/s com comando 1,0 (900 rpm em vazio, roda de 42 mm)


class Pista(object):
    def __init__(self, arq, mm_px=1.0):
        d = json.load(open(arq))
        self.d = d
        pw, ph = d["placa_mm"]
        self.w, self.h = pw, ph * d.get("placas", 1)
        self.mm_px = mm_px
        self.centro = np.array(d["centro_mm"], float)          # x direita, y para baixo (foto)
        img = np.full((int(self.h / mm_px) + 1, int(self.w / mm_px) + 1), BRANCO, np.float32)
        esp = max(1, int(round(d["largura_linha_mm"] / mm_px)))
        for t in d.get("tracos_mm", [d["centro_mm"]]):        # tudo o que esta pintado (bifurcacoes, cruzamentos)
            pts = np.round(np.array(t) / mm_px).astype(np.int32).reshape(-1, 1, 2)
            cv2.polylines(img, [pts], False, PRETO, esp, cv2.LINE_AA)
        for mk in d.get("marcas_mm", []):                     # losango do box etc.
            cv2.fillPoly(img, [np.round(np.array(mk) / mm_px).astype(np.int32)], PRETO)
        self.img = img

    def amostrar(self, x, y):
        """Cinza nos pontos (mm, eixo da foto); fora das placas = chao."""
        mx = (x / self.mm_px).astype(np.float32)
        my = (y / self.mm_px).astype(np.float32)
        return cv2.remap(self.img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=CHAO)


def raios_camera(tilt_graus, lente='olho_de_peixe'):
    """Ponto do chao (frente, esquerda) em mm, no referencial do carro, para cada pixel; NaN = ceu.
    olho_de_peixe: equidistante (angulo proporcional a distancia ao centro), como a IMX219-160; pinhole: lente comum.
    Nos dois, o campo vertical e VFOV."""
    u, v = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    px, py = u - W / 2, v - H / 2
    if lente == 'pinhole':
        f = (H / 2.0) / math.tan(math.radians(VFOV / 2))
        dx, dy = px / f, py / f
    else:
        fe = (H / 2.0) / math.radians(VFOV / 2)       # pixels por radiano
        r = np.hypot(px, py); th = r / fe
        k = np.where(r > 1e-9, np.tan(np.minimum(th, math.radians(89))) / np.maximum(r, 1e-9), 1.0 / fe)
        dx, dy = px * k, py * k
    a = math.radians(tilt_graus)
    zc = np.array([math.cos(a), 0, -math.sin(a)])     # frente da camera (para baixo)
    xc = np.array([0, -1.0, 0])                      # direita da imagem
    yc = np.array([-math.sin(a), 0, -math.cos(a)])   # baixo da imagem
    d = dx[..., None] * xc + dy[..., None] * yc + zc
    t = np.where(d[..., 2] < -1e-6, CAM_Z / -d[..., 2], np.nan)
    frente = CAM_X + t * d[..., 0]
    esquerda = t * d[..., 1]
    return frente, esquerda


def vista(pista, pose, raios, ruido, rng):
    x, y, th = pose                                   # x, y da foto (y para baixo); th: direcao em graus da foto
    fr, es = raios
    c, s = math.cos(th), math.sin(th)
    # na foto y cresce para baixo: "esquerda" do carro = rotacao de -90 graus da frente
    wx = x + fr * c + es * s
    wy = y + fr * s - es * c
    img = pista.amostrar(np.nan_to_num(wx, nan=-1e6), np.nan_to_num(wy, nan=-1e6))
    img = img + rng.normal(0, ruido, img.shape)
    return np.clip(img, 0, 255).astype(np.uint8)


def progresso(pista, x, y, i0):
    """(indice, distancia) do ponto da linha mais perto, procurando so perto de onde o carro estava (i0): no
    cruzamento a linha passa 2 vezes pelo mesmo lugar e o ponto mais perto do mundo todo pode ser o errado."""
    a, b = max(0, i0 - 10), min(len(pista.centro), i0 + 40)
    d = np.hypot(pista.centro[a:b, 0] - x, pista.centro[a:b, 1] - y)
    k = int(np.argmin(d))
    return a + k, float(d[k])


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--pista', default=PISTA_PADRAO)
    ap.add_argument('--angulo', type=float, default=45.0, help='angulo da camera (graus abaixo da horizontal)')
    ap.add_argument('--lente', choices=['olho_de_peixe', 'pinhole'], default='olho_de_peixe')
    ap.add_argument('--v-max', type=float, help='sobrescreve controle.v_max')
    ap.add_argument('--ajuste', action='append', default=[], help='secao.chave=valor (ex.: controle.kp=0.9)')
    ap.add_argument('--carga', type=float, default=0.7, help='fracao da rotacao em vazio que sobra em carga')
    ap.add_argument('--atraso-ms', type=float, default=60.0, help='camera -> roda (quadro + processamento + serial)')
    ap.add_argument('--tempo', type=float, default=20.0, help='tempo maximo simulado (s)')
    ap.add_argument('--ruido', type=float, default=4.0)
    ap.add_argument('--video', help='grava o que a camera viu (mp4)')
    ap.add_argument('--saida', default=os.path.join(AQUI, '..', 'dados', 'simulacao.png'))
    a = ap.parse_args()

    ajustes = {}
    for aj in a.ajuste:
        chave, valor = aj.split('=')
        sec, k = chave.split('.')
        ajustes.setdefault(sec, {})[k] = float(valor)
    if a.v_max is not None:
        ajustes.setdefault('controle', {})['v_max'] = a.v_max
    cfg = configuracao.carregar_config(ajustes=ajustes)
    pista = Pista(a.pista)
    raios = raios_camera(a.angulo, a.lente)
    det_ = DetectorLinha(cfg["visao"], CALIB)
    ctrl = controle.Controlador(cfg["controle"], cfg["parada"])
    rng = np.random.RandomState(0)

    # largada: no inicio da linha, apontando para o segundo ponto, eixo 40 mm antes da borda
    p0, p1 = pista.centro[0], pista.centro[8]
    th = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    x, y = p0[0] + 40 * math.cos(th), p0[1] + 40 * math.sin(th)
    dt = 1.0 / 60
    n_atraso = max(0, int(round(a.atraso_ms / 1000.0 / dt)))
    fila = [(0.0, 0.0)] * n_atraso
    pwm_e = pwm_d = 0.0                     # rampa da ESP32: 10 unidades de 1000 por ms = 0,6 por quadro
    ve = vd = 0.0
    tau = 0.08                              # constante de tempo do motor + carro (s)
    rampa = 10.0 / 1000 * 1000 * dt
    ctrl.iniciar(0.0)
    traj, desvios, eventos = [], [], []
    idx = 0
    gravador = None
    if a.video:
        gravador = cv2.VideoWriter(a.video, cv2.VideoWriter_fourcc(*'mp4v'), 60, (W, H), False)
    t = 0.0
    while t < a.tempo:
        img = vista(pista, (x, y, th), raios, a.ruido, rng)
        if gravador:
            gravador.write(img)
        det = det_.processar(img)
        esq, dir_, info = ctrl.atualizar(det, t)
        if det.get("cruzamento"):
            eventos.append(t)
        fila.append((esq, dir_))
        ce, cd = fila.pop(0)
        pwm_e += max(-rampa, min(rampa, ce - pwm_e))
        pwm_d += max(-rampa, min(rampa, cd - pwm_d))
        alvo_e, alvo_d = pwm_e * V_POR_COMANDO * a.carga, pwm_d * V_POR_COMANDO * a.carga
        ve += (alvo_e - ve) * dt / tau
        vd += (alvo_d - vd) * dt / tau
        v = (ve + vd) / 2
        w = (ve - vd) / BITOLA              # roda esquerda mais rapida = vira para a direita (horario na foto)
        th += w * dt
        x += v * math.cos(th) * dt
        y += v * math.sin(th) * dt
        traj.append((t, x, y, v))
        idx, dl = progresso(pista, x, y, idx)
        desvios.append(dl)
        if dl > 120:                         # o eixo a mais de 12 cm da linha: saiu da pista
            eventos_saida = t
            break
        t += dt
        if ctrl.estado == controle.PARADO:
            break
    if gravador:
        gravador.release()

    traj = np.array(traj)
    dist = np.sum(np.hypot(np.diff(traj[:, 1]), np.diff(traj[:, 2])))
    percorrido = idx / float(len(pista.centro) - 1)
    saiu = desvios and desvios[-1] > 120
    print('estado final: %s (%s) em %.2f s%s' % (ctrl.estado, getattr(ctrl, 'motivo', ''), t,
                                              ' -- SAIU DA PISTA (eixo a mais de 12 cm da linha)' if saiu else ''))
    print('andou %.0f mm; percorreu %.0f %% da linha; velocidade media %.2f m/s, maxima %.2f m/s'
          % (dist, 100 * percorrido, dist / max(t, 1e-6) / 1000, traj[:, 3].max() / 1000))
    print('desvio do eixo ate a linha: medio %.0f mm, maximo %.0f mm (a linha tem 20 mm)'
          % (np.mean(desvios), np.max(desvios)))
    print('quadros com cruzamento detectado: %d' % len(eventos))
    print('tempo ate o fim da linha: %s' % ('%.2f s' % t if percorrido > 0.97 else 'nao chegou'))

    fundo = cv2.cvtColor(pista.img.astype(np.uint8), cv2.COLOR_GRAY2BGR)
    pts = np.round(traj[:, 1:3] / pista.mm_px).astype(np.int32).reshape(-1, 1, 2)
    cv2.polylines(fundo, [pts], False, (0, 0, 255), 3, cv2.LINE_AA)
    cv2.circle(fundo, tuple(pts[0, 0]), 10, (0, 160, 0), -1)
    cv2.circle(fundo, tuple(pts[-1, 0]), 10, (255, 0, 0), -1)
    cv2.imwrite(a.saida, fundo)
    print('trajetoria (vermelho; verde = largada, azul = fim):', os.path.normpath(a.saida))


if __name__ == '__main__':
    principal()
