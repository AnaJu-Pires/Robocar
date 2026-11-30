"""Planta cotada para fazer a pista com fita: desenho com pontos numerados + tabela de medidas (cm, canto de cima a esquerda)."""
import json, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
AQUI = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(AQUI, 'pista.json'))); W, H = d['placa_mm']
fig = plt.figure(figsize=(16.5, 11.7))
ax = fig.add_axes([0.02, 0.30, 0.96, 0.64])
ax.add_patch(Rectangle((0, 0), W, H, fill=False, ec='k', lw=1.2))
for k in range(0, W + 1, 500): ax.plot([k, k], [0, H], c='0.92', lw=0.8, zorder=0); ax.text(k, -25, '%d' % (k // 10), ha='center', fontsize=7, color='0.5')
for k in range(0, H + 1, 500): ax.plot([0, W], [k, k], c='0.92', lw=0.8, zorder=0); ax.text(-25, k, '%d' % (k // 10), va='center', ha='right', fontsize=7, color='0.5')
for t in d['tracos_mm']:
    t = np.array(t); ax.plot(t[:, 0], t[:, 1], c='k', lw=5, solid_capstyle='butt')
r = np.array(d['centro_mm']); ax.plot(r[:, 0], r[:, 1], c='tab:red', lw=1.2, ls='--')
for k in range(60, len(r) - 20, 160):
    ax.annotate('', r[k + 6], r[k], arrowprops=dict(arrowstyle='-|>', color='tab:red', lw=1.5, mutation_scale=16))
for mk in d['marcas_mm']: ax.add_patch(Polygon(mk, closed=True, color='k'))
linhas = []
def ponto(xy, txt, cor='tab:blue', mk='o'):
    n = len(linhas) + 1
    ax.plot(*xy, mk, c=cor, ms=7, mew=2, zorder=5)
    ax.text(xy[0] + 25, xy[1] - 25, str(n), color=cor, fontsize=11, weight='bold', zorder=6)
    linhas.append((n, txt, '(%.0f ; %.0f)' % (xy[0] / 10, xy[1] / 10)))
for m in d['marcos']:
    extra = ''
    if 'centro' in m: extra = ' | centro da curva (%.0f ; %.0f), raio %.0f cm' % (m['centro'][0] / 10, m['centro'][1] / 10, m['raio'] / 10)
    if 'centros' in m: extra = ' | centros dos arcos (%.0f ; %.0f) e (%.0f ; %.0f), raio %.0f cm' % (
        m['centros'][0][0] / 10, m['centros'][0][1] / 10, m['centros'][1][0] / 10, m['centros'][1][1] / 10, m['raio'] / 10)
    import re
    ponto(m['xy'], re.sub(r'^\d+\. ', '', m['nome']) + extra)
    for c in ([m['centro']] if 'centro' in m else m.get('centros', [])):
        ax.plot(*c, '+', c='tab:green', ms=10, mew=1.5)
for nome, (p, q) in d['distratores'].items():
    if 'circulo' in nome or 'ramo' in nome or 'box' in nome: continue
    ponto(p, __import__('re').sub(r'^\d+\. ', '', nome) + ': de', 'tab:orange'); ponto(q, '... ate', 'tab:orange')
for c in d['box_mm']['cantos']: pass
ponto(d['box_mm']['cantos'][0], 'box: canto (centro da fita); box 27 x 17 cm POR DENTRO, fita por fora', 'k')
ponto(d['box_mm']['cantos'][2], 'box: canto oposto', 'k')
rc = d['rotatoria']; ax.plot(*rc['centro'], '+', c='tab:green', ms=12, mew=2)
ponto(rc['centro'], 'centro da rotatoria, raio %.0f cm (circulo inteiro pintado)' % (rc['raio'] / 10), 'tab:green', '+')
ax.set_xlim(-60, W + 20); ax.set_ylim(H + 20, -60); ax.set_aspect('equal'); ax.axis('off')
fig.suptitle('Pista de TESTE com todos os elementos do regulamento | area %.1f x %.1f m | rota %.1f m (vermelho tracejado = caminho) | '
             'medidas em cm a partir do canto de CIMA a ESQUERDA' % (W / 1000, H / 1000, d['comprimento_rota_mm'] / 1000), fontsize=11, y=0.985)
tx = fig.add_axes([0.02, 0.01, 0.96, 0.28]); tx.axis('off')
meio = (len(linhas) + 1) // 2
for col, bloco in enumerate((linhas[:meio], linhas[meio:])):
    for i, (n, txt, xy) in enumerate(bloco):
        tx.text(0.0 + col * 0.5, 1 - i * 0.068, '%2d  %s  %s' % (n, xy, txt), fontsize=8.3, family='monospace', va='top')
tx.text(0, 0.06, 'O ramo da bifurcacao (Y) sai em 6 e volta em 7, abrindo 15 cm para a direita (arco de raio 24 cm).\nCirculos e curvas: barbante num prego no centro (+ verde) com o lapis no raio. Retas: linha esticada. '
        'Fita isolante preta 19-20 mm centrada no risco; nas curvas, cortes na borda de fora.\nBox: contorno de fita 27 x 17 cm por dentro; a linha acaba no meio da borda de entrada.',
        fontsize=8.5, va='top')
fig.savefig(os.path.join(AQUI, 'planta_para_fita.png'), dpi=110); fig.savefig(os.path.join(AQUI, 'planta_para_fita.pdf'))
