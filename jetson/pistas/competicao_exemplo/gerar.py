"""Pista de exemplo no estilo da Figura 4 do regulamento (Micro), com os elementos da Figura 3.

  reta de largada com curva em S -> entra no circulo grande pelo losango (box) -> oito: sai pela tangente (bifurcacao),
  cruza a outra tangente (intersecao fora de 90 graus), da a volta no circulo pequeno (cortado por uma linha reta:
  2 cruzamentos de 90 graus), volta pela outra tangente, completa o circulo grande e para no losango.
Gera pista.json (tracos = tudo o que esta pintado; rota = o caminho certo), pista.png (1 px = 1 mm) e pista.svg.
Medidas em mm, x para a direita, y para baixo.
"""
import json, math, os, sys
import numpy as np
import cv2

AQUI = os.path.dirname(os.path.abspath(__file__))
PASSO = 5.0
DUAS_PLACAS = '--2placas' in sys.argv                # versao que cabe nas 2 placas do laboratorio (2246 x 1123 mm)
if DUAS_PLACAS:
    AQUI = os.path.join(AQUI, '..', 'competicao_2placas'); os.makedirs(AQUI, exist_ok=True)
    W, H = 2246, 1123
    C1, R1 = np.array([560.0, 600.0]), 400.0
    C2, R2 = np.array([1830.0, 600.0]), 150.0
    CORTE_SOBRA, Rs, DESLOC, RETA_J = 180.0, 200.0, -110.0, 120.0
else:
    W, H = 3400, 2000
    C1, R1 = np.array([1150.0, 1050.0]), 650.0      # circulo grande
    C2, R2 = np.array([2600.0, 1050.0]), 150.0      # circulo pequeno (regra: raio >= 100)
    CORTE_SOBRA, Rs, DESLOC, RETA_J = 250.0, 300.0, 250.0, 450.0

def arco(c, r, a0, a1, horario):
    """Pontos do arco de a0 a a1 (graus, eixo da foto: 0 = direita, 90 = baixo); horario = visualmente horario."""
    if horario:
        while a1 < a0: a1 += 360
    else:
        while a1 > a0: a1 -= 360
    n = max(2, int(abs(math.radians(a1 - a0)) * r / PASSO))
    a = np.radians(np.linspace(a0, a1, n))
    return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]

def reta(p, q):
    n = max(2, int(np.linalg.norm(q - p) / PASSO))
    return np.linspace(p, q, n)

def ang(c, p):
    return math.degrees(math.atan2(p[1] - c[1], p[0] - c[0]))

# tangentes internas: passam pelo ponto P que divide C1-C2 na razao R1:R2
D = np.linalg.norm(C2 - C1)
P = C1 + (C2 - C1) * R1 / (R1 + R2)
def tangente(c, r, s):
    d = np.linalg.norm(P - c); phi = math.asin(r / d); base = math.atan2(c[1] - P[1], c[0] - P[0])
    a = base + s * phi                                   # direcao de P para o ponto de tangencia
    L = math.sqrt(d * d - r * r)
    return P + L * np.array([math.cos(a), math.sin(a)])
T1u, T1l = tangente(C1, R1, +1), tangente(C1, R1, -1)
if T1u[1] > T1l[1]: T1u, T1l = T1l, T1u
T2u, T2l = tangente(C2, R2, -1), tangente(C2, R2, +1)
if T2u[1] > T2l[1]: T2u, T2l = T2l, T2u
cruz = math.degrees(2 * math.asin(R1 / np.linalg.norm(P - C1)))

# largada: vem da esquerda, curva em S (2 arcos de 300 mm) e entra tangente no topo do circulo grande (J)
J = C1 + [0, -R1]
y0 = J[1] + DESLOC                                        # a reta de largada fica DESLOC abaixo (>0) ou acima (<0) do J
ds = abs(DESLOC) / 2                                      # cada arco do S desloca metade
th = math.degrees(math.acos(1 - ds / Rs))
xs = J[0] - RETA_J - 2 * Rs * math.sin(math.radians(th))
largada = reta(np.array([min(150.0, xs - 60.0), y0]), np.array([xs, y0]))
if DESLOC > 0:                                            # sobe ate o J
    s1 = arco(np.array([xs, y0 - Rs]), Rs, 90, 90 - th, False)
    c2_ = np.array([s1[-1][0] + Rs * math.sin(math.radians(th)), J[1] + Rs])
    s2 = arco(c2_, Rs, 270 - th, 270, True)
else:                                                     # desce ate o J
    s1 = arco(np.array([xs, y0 + Rs]), Rs, 270, 270 + th, True)
    c2_ = np.array([s1[-1][0] + Rs * math.sin(math.radians(th)), J[1] - Rs])
    s2 = arco(c2_, Rs, 90 + th, 90, False)
entrada = reta(s2[-1], J)

rota = np.vstack([largada, s1[1:], s2[1:], entrada[1:],
                  arco(C1, R1, -90, ang(C1, T1u), True)[1:],      # circulo grande, horario, ate a tangente de cima
                  reta(T1u, T2l)[1:],                              # tangente descendo (cruza a outra em P)
                  arco(C2, R2, ang(C2, T2l), ang(C2, T2u), False)[1:],  # circulo pequeno, anti-horario
                  reta(T2u, T1l)[1:],                              # outra tangente
                  arco(C1, R1, ang(C1, T1l), 270, True)[1:]])      # resto do circulo grande ate o J (box)
corte = reta(C2 + [0, -R2 - CORTE_SOBRA], C2 + [0, R2 + CORTE_SOBRA])               # reta que corta o circulo pequeno (2 x 90 graus)
tracos = [np.vstack([largada, s1[1:], s2[1:], entrada[1:]]), arco(C1, R1, 0, 360, True), arco(C2, R2, 0, 360, True),
          reta(T1u, T2l), reta(T2u, T1l), corte]
L = 45.0                                                             # losango do box (60 mm de lado, preto)
losango = [J + [0, -L], J + [L, 0], J + [0, L], J + [-L, 0]]
comp = float(np.sum(np.hypot(*np.diff(rota, axis=0).T)))
d = dict(descricao=__doc__.strip().split('\n')[0], placa_mm=[W, H], placas=1, largura_linha_mm=20.0,
         centro_mm=[[round(a, 1), round(b, 1)] for a, b in rota],
         tracos_mm=[[[round(a, 1), round(b, 1)] for a, b in t] for t in tracos],
         marcas_mm=[[[round(a, 1), round(b, 1)] for a, b in losango]],
         comprimento_rota_mm=round(comp), raio_minimo_mm=min(R2, Rs), pontos_mm=dict(C1=C1.tolist(), R1=R1, C2=C2.tolist(), R2=R2, J=J.tolist(), P=P.tolist(), T1_cima=T1u.tolist(), T1_baixo=T1l.tolist(), T2_cima=T2u.tolist(), T2_baixo=T2l.tolist(), largada=largada[0].tolist(), S_inicio=s1[0].tolist(), S_meio=s1[-1].tolist(), S_fim=s2[-1].tolist(), S_centro1=(s1[0]+([0,-Rs] if DESLOC>0 else [0,Rs])).tolist(), S_centro2=c2_.tolist(), corte_cima=corte[0].tolist(), corte_baixo=corte[-1].tolist()),
         angulo_cruzamento_tangentes_graus=round(cruz, 1),
         observacoes='A largada fica ANTES do losango: o robo passa por ele no comeco e tem de parar nele no fim '
                     '(a regra nao diz como o box e marcado; pergunta 1 do docs/01_regulamento.md).')
json.dump(d, open(os.path.join(AQUI, 'pista.json'), 'w'))

img = np.full((H, W, 3), 255, np.uint8)
for k in range(0, W, 100): cv2.line(img, (k, 0), (k, H), (238, 238, 238), 1)
for k in range(0, H, 100): cv2.line(img, (0, k), (W, k), (238, 238, 238), 1)
for t in tracos:
    cv2.polylines(img, [np.round(t).astype(np.int32).reshape(-1, 1, 2)], False, (0, 0, 0), 20, cv2.LINE_AA)
cv2.fillPoly(img, [np.round(np.array(losango)).astype(np.int32)], (0, 0, 0))
cv2.circle(img, tuple(np.round(rota[0]).astype(int)), 18, (0, 170, 0), -1)
seta = rota[len(rota) // 3]; seta2 = rota[len(rota) // 3 + 12]
cv2.arrowedLine(img, tuple(np.round(seta).astype(int)), tuple(np.round(seta2).astype(int)), (0, 0, 220), 8, tipLength=0.6)
cv2.putText(img, 'rota: %.1f m | raio min %d mm | tangentes se cruzam a %.0f graus | grade 10 cm' % (comp / 1000, min(R2, Rs), cruz),
            (30, H - 40), 0, 1.4, (90, 90, 90), 3)
cv2.imwrite(os.path.join(AQUI, 'pista.png'), img)
def svgp(t): return ' '.join(('M' if i == 0 else 'L') + '%.1f,%.1f' % tuple(p) for i, p in enumerate(t))
open(os.path.join(AQUI, 'pista.svg'), 'w').write(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">'
    f'<rect width="{W}" height="{H}" fill="white"/>'
    + ''.join(f'<path d="{svgp(t)}" fill="none" stroke="black" stroke-width="20"/>' for t in tracos)
    + '<polygon points="%s" fill="black"/>' % ' '.join('%.1f,%.1f' % tuple(p) for p in losango) + '</svg>\n')
print('rota %.0f mm, cruzamento das tangentes %.1f graus, T1u %s T2l %s' % (comp, cruz, T1u.round(), T2l.round()))
