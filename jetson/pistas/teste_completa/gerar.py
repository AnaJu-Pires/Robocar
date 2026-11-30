"""Pista de TESTE com todos os elementos do regulamento (Micro, §3.2.3 e Figura 3), para fazer com fita no chao.
Area 3,2 x 2,2 m. mm; x para a direita, y para baixo; heading 0 = direita, angulo > 0 = vira a DIREITA (horario).
"""
import json, math, os
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); PASSO = 5.0
W, H = 3200, 2200

class T:
    def __init__(s, x, y, h): s.p = np.array([x, y], float); s.h = h; s.pts = [s.p.copy()]; s.m = []
    def marco(s, nome, **kw): s.m.append(dict(nome=nome, xy=s.p.round(0).tolist(), **kw))
    def reta(s, L):
        d = np.array([math.cos(math.radians(s.h)), math.sin(math.radians(s.h))]); n = max(2, int(L / PASSO))
        s.pts += [s.p + d * L * k / n for k in range(1, n + 1)]; s.p = s.p + d * L
    def ate(s, x=None, y=None):
        if x is not None: s.reta(abs(x - s.p[0]))
        else: s.reta(abs(y - s.p[1]))
    def arco(s, R, ang):
        sg = 1 if ang > 0 else -1
        c = s.p + R * np.array([math.cos(math.radians(s.h + 90 * sg)), math.sin(math.radians(s.h + 90 * sg))])
        a0 = math.degrees(math.atan2(s.p[1] - c[1], s.p[0] - c[0])); n = max(2, int(abs(math.radians(ang)) * R / PASSO))
        s.pts += [c + R * np.array([math.cos(math.radians(a0 + ang * k / n)), math.sin(math.radians(a0 + ang * k / n))])
                  for k in range(1, n + 1)]
        s.p = s.pts[-1].copy(); s.h += ang; return c.round(0).tolist()

def reta(p, q, n=None):
    p, q = np.array(p, float), np.array(q, float); n = n or max(2, int(np.linalg.norm(q - p) / PASSO))
    return np.linspace(p, q, n)

t = T(250, 1850, 0); t.marco('1. LARGADA')
t.ate(x=700); t.marco('2. comeca a curva em S')
c1 = t.arco(300, -60); c2 = t.arco(300, 60); t.marco('fim do S', centros=[c1, c2], raio=300)
t.ate(x=2300); t.marco('5. entra na rotatoria (vira a direita)')
cr = t.arco(250, 90) if False else None
# rotatoria: centro (2550,1550) R 250; entra pelo oeste, roda no sentido anti-horario 270 graus, sai pelo norte
C_ROT = np.array([2550.0, 1550.0]); R_ROT = 250.0
t.h = 90; t.arco(R_ROT, -270)                     # anti-horario (visto de cima): sul -> leste -> norte
t.h = 270; t.marco('sai da rotatoria pelo norte (vira a direita)')
t.ate(y=1150); t.marco('6. comeca a bifurcacao em Y (os 2 ramos se juntam)')
p_bif = t.p.copy(); t.ate(y=700); t.marco('fecha a bifurcacao')
t.ate(y=600); cc = t.arco(300, -90); t.marco('7. fim da curva de 90 graus', centro=cc, raio=300)
t.ate(x=1500); ch1 = t.arco(150, -180); t.marco('8. fim do 1o retorno em U', centro=ch1, raio=150)
t.ate(x=1700); ch2 = t.arco(150, 180); t.marco('9. fim do 2o retorno em U', centro=ch2, raio=150)
t.ate(x=600); cc2 = t.arco(100, -90); t.marco('10. fim da curva fechada (raio minimo da regra: 10 cm)', centro=cc2, raio=100)
t.ate(y=1300); t.marco('11. BOX: a linha acaba na borda de entrada do box (contorno de fita 27 x 17 cm, por dentro)')
rota = np.array(t.pts)

# o que esta pintado mas NAO e a rota (o carro tem de ignorar / escolher certo)
dec = {}
dec['3. cruzamento de 90 graus'] = reta((1600, 1350), (1600, 1750))
a = math.radians(60); cx = np.array([1950.0, 1550.0]); u = np.array([math.cos(a), math.sin(a)])
dec['4. intersecao a 60 graus'] = reta(cx - 250 * u, cx + 250 * u)
dec['rotatoria (circulo)'] = np.array([C_ROT + R_ROT * np.array([math.cos(q), math.sin(q)]) for q in np.linspace(0, 2 * math.pi, 330)])
dec['rotatoria: saida leste (nao sai)'] = reta(C_ROT + [R_ROT, 0], C_ROT + [R_ROT + 250, 0])
dec['rotatoria: saida sul (nao sai)'] = reta(C_ROT + [0, R_ROT], C_ROT + [0, R_ROT + 250])
# ramo da bifurcacao: abre 150 mm para a direita (leste) e volta
L = 450.0; f = 150.0; Rb = (L * L / 4 + f * f) / (2 * f); cb = np.array([p_bif[0] - (Rb - f), p_bif[1] - L / 2])
q0 = math.atan2(p_bif[1] - cb[1], p_bif[0] - cb[0]); q1 = math.atan2(p_bif[1] - L - cb[1], p_bif[0] - cb[0])
dec['6. ramo da bifurcacao'] = np.array([cb + Rb * np.array([math.cos(q), math.sin(q)]) for q in np.linspace(q0, q1, 80)])
# trecho da rota que atravessa a rotatoria pelo lado oeste (entrada) ja esta na rota; o circulo cobre o resto

# box como o da equipe e o informado pela organizacao (~270 x 170 mm, D-047): contorno de fita; a linha termina no
# meio da borda de entrada. Medidas por DENTRO da fita (a fita de 20 mm fica do lado de fora)
J = rota[-1]; d = rota[-1] - rota[-3]; d /= np.linalg.norm(d); n = np.array([-d[1], d[0]])
BX_L, BX_W, F = 270.0, 170.0, 20.0
e0 = J + d * (F / 2)                                   # centro da fita da borda de entrada
cantos = [e0 + n * (BX_W / 2 + F / 2), e0 - n * (BX_W / 2 + F / 2),
          e0 - n * (BX_W / 2 + F / 2) + d * (BX_L + F), e0 + n * (BX_W / 2 + F / 2) + d * (BX_L + F)]
box = np.vstack([reta(cantos[k], cantos[(k + 1) % 4]) for k in range(4)] + [cantos[0][None, :]])
dec['box (contorno)'] = box
losango = []
comp = float(np.sum(np.hypot(*np.diff(rota, axis=0).T)))

# conferencias: dentro da area; nenhuma linha passa a menos de 200 mm de outra fora dos cruzamentos e junções
assert rota[:, 0].min() > 100 and rota[:, 0].max() < W - 100 and rota[:, 1].min() > 100 and rota[:, 1].max() < H - 100
todos = [rota] + list(dec.values())
from scipy.spatial import cKDTree
def paralelas_perto(tracos, limite=200.0, raio_cruz=260.0):
    """Pontos onde uma linha corre a menos de `limite` de OUTRA linha, fora dos cruzamentos/juncoes (a camera
    confundiria as duas). Tinta compartilhada (rota em cima do circulo da rotatoria) nao conta."""
    arv = [cKDTree(t) for t in tracos]
    cruz = []
    for i in range(len(tracos)):
        for j in range(i + 1, len(tracos)):
            dd, _ = arv[j].query(tracos[i]); cruz += tracos[i][dd < 12].tolist()
    cruz = np.array(cruz) if cruz else np.zeros((0, 2)); ac = cKDTree(cruz) if len(cruz) else None
    ruins = []
    for i, t in enumerate(tracos):
        for j, u in enumerate(tracos):
            if i == j: continue
            dd, _ = arv[j].query(t)
            m = (dd > 30) & (dd < limite)
            if ac is not None:
                dc, _ = ac.query(t); m &= dc > raio_cruz
            ruins += t[m].round(0).tolist()
    return ruins
perto = paralelas_perto(todos)
json.dump(dict(placa_mm=[W, H], placas=1, largura_linha_mm=20.0, centro_mm=rota.round(1).tolist(),
               tracos_mm=[tr.round(1).tolist() for tr in todos], marcas_mm=[], box_mm=dict(cantos=np.array(cantos).round(0).tolist(), dentro=[BX_L, BX_W]),
               marcos=t.m, distratores={k: [v[0].round(0).tolist(), v[-1].round(0).tolist()] for k, v in dec.items()},
               rotatoria=dict(centro=C_ROT.tolist(), raio=R_ROT), comprimento_rota_mm=round(comp)),
          open(os.path.join(AQUI, 'pista.json'), 'w'))
print('rota %.1f m; pontos com linhas a < 20 cm (fora dos cruzamentos): %d' % (comp / 1000, len(perto)))
if perto: print(perto[:20])
