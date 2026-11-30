"""Planta para riscar e colar a fita (gera planta_para_fita.png e .pdf). Medidas em cm, do canto de CIMA a ESQUERDA."""
import json, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle

import sys
AQUI = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(AQUI, 'pista.json')))
W, H = d['placa_mm']; p = {k: np.array(v) if isinstance(v, list) else v for k, v in d['pontos_mm'].items()}
RS = float(np.linalg.norm(np.array(d['pontos_mm']['S_inicio']) - np.array(d['pontos_mm']['S_centro1'])))
cm = lambda v: '(%.0f ; %.0f)' % (v[0] / 10, v[1] / 10)
fig, ax = plt.subplots(figsize=(16.5, 11.7))
ax.add_patch(Rectangle((0, 0), W, H, fill=False, lw=1.5, ec='k'))
if d.get('placas', 1) == 1 and abs(W - 2246) < 5:
    ax.plot([W / 2, W / 2], [0, H], ls='--', c='0.6', lw=1)
    ax.text(W / 2 + 8, H - 15, 'emenda das 2 placas', color='0.5', fontsize=9)
for t in d['tracos_mm']:
    t = np.array(t); ax.plot(t[:, 0], t[:, 1], c='k', lw=6, solid_capstyle='butt')
ax.add_patch(Polygon(d['marcas_mm'][0], closed=True, color='k'))
def ponto(nome, v, dx=15, dy=-15, cor='tab:red', txt=None):
    ax.plot(*v, 'o', c=cor, ms=7, zorder=5)
    k_ = W / 2246.0
    ax.annotate((txt or nome) + '\n' + cm(v), v, (v[0] + dx * k_, v[1] + dy * k_), fontsize=9, color=cor, zorder=6,
                arrowprops=dict(arrowstyle='-', color=cor, lw=0.6))
for k, (nome, raio) in {'C1': ('centro do circulo grande', p['R1']), 'C2': ('centro do circulo pequeno', p['R2'])}.items():
    ax.plot(*p[k], '+', c='tab:blue', ms=18, mew=2)
    ax.annotate('%s\n%s  raio %.0f cm' % (nome, cm(p[k]), raio / 10), p[k], (p[k][0] - 120, p[k][1] + 70) if k == 'C1' else (p[k][0] + 170, p[k][1] - 30), fontsize=10,
                color='tab:blue')
    ax.plot([p[k][0], p[k][0] + raio], [p[k][1], p[k][1]], c='tab:blue', lw=1)
for k, (cx, txt) in {'S_centro1': (0, 'centro do 1o arco do S'), 'S_centro2': (0, 'centro do 2o arco do S')}.items():
    ax.plot(*p[k], 'x', c='tab:green', ms=10, mew=2)
    ax.annotate('%s %s, raio %.0f cm' % (txt, cm(p[k]), RS / 10), p[k], (p[k][0] + 15, p[k][1] + (30 if p[k][1] > 100 else 12)), fontsize=8, color='tab:green')
ponto('largada', p['largada'], -20, -45, 'tab:green', 'LARGADA (inicio da fita)')
ponto('S_inicio', p['S_inicio'], -10, 95, 'tab:green', 'comeca o S')
ponto('S_fim', p['S_fim'], -90, -120, 'tab:green', 'fim do S (reta ate o J)')
ponto('J', p['J'], 60, -70, 'k', 'J: losango 6 x 6 cm (box)')
ponto('T1_cima', p['T1_cima'], 20, -30, txt='reta 1 sai do circulo')
ponto('T2_baixo', p['T2_baixo'], -120, 110, txt='reta 1 chega no circulo')
ponto('T2_cima', p['T2_cima'], -120, -110, txt='reta 2 sai do circulo')
ponto('T1_baixo', p['T1_baixo'], 20, 40, txt='reta 2 chega no circulo')
ponto('P', p['P'], -60, 110, 'tab:purple', 'X: as retas se cruzam')
ponto('corte_cima', p['corte_cima'], 20, 0, 'tab:orange', 'reta vertical (corta o circulo)')
ponto('corte_baixo', p['corte_baixo'], 20, 0, 'tab:orange', 'fim da reta vertical')
ax.set_xlim(-30, W + 30); ax.set_ylim(H + 30, -60); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('Pista estilo Figura 4 do regulamento: %.0f x %.0f cm | rota %.1f m | coordenadas em cm a partir do canto '
             'de CIMA a ESQUERDA (x para a direita, y para baixo)' % (W / 10, H / 10, d['comprimento_rota_mm'] / 1000), fontsize=11)
txt = ('COMO MARCAR: 1) risque a lapis os pontos pelas coordenadas (trena a partir do canto de cima a esquerda). '
       '2) circulos: barbante preso num prego no centro + lapis na ponta (raio %.0f cm e %.0f cm). '
       '3) retas: linha esticada entre os pontos vermelhos de cada reta. 4) S: 2 arcos de raio %.0f cm pelos centros verdes. '
       '5) fita isolante PRETA de 19-20 mm CENTRADA no risco; nas curvas, cortes pequenos na borda de fora deixam a fita '
       'deitar sem rugas. 6) losango: quadrado de 6 x 6 cm girado 45 graus, preenchido com fita. '
       'ROTA: largada -> S -> losango -> circulo grande (horario) -> reta 1 -> circulo pequeno (anti-horario) -> reta 2 -> '
       'resto do circulo grande -> PARA no losango (box).' % (p['R1'] / 10, p['R2'] / 10, RS / 10))
fig.text(0.02, 0.03, txt, fontsize=9.5, wrap=True)
fig.savefig(os.path.join(AQUI, 'planta_para_fita.png'), dpi=110, bbox_inches='tight')
fig.savefig(os.path.join(AQUI, 'planta_para_fita.pdf'), bbox_inches='tight')
