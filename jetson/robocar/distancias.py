"""Calibracao de distancias em relacao ao EIXO das rodas (logica pura; sem camera). D-050.

Uma fita ATRAVESSADA no chao, a uma distancia medida do eixo, aparece numa linha (y) da imagem. Com 3 ou mais
pontos, o modelo do chao plano visto em perspectiva, d = a + b / (y - c), da a distancia de qualquer linha da
imagem: a borda de baixo (distancia cega: a linha some ai), o centro de cada faixa e o topo da regiao analisada.
Com o tamanho do chassi e do box, sugere controle.avanco_cm (fim da linha) e controle.box_cm (box).
"""

import cv2
import numpy as np


def mascara_escuro(cinza, separacao_min=25.0):
    """Escuro por Otsu (a fita atravessada e grande e escura; aqui nao ha sombra a filtrar). O limiar local
    da visao erra o centro da fita perto da borda de baixo (a janela da mediana fica cheia de fita)."""
    t, mascara = cv2.threshold(cinza, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    claros, escuros = cinza[cinza > t], cinza[cinza <= t]
    if claros.size == 0 or escuros.size == 0 or np.median(claros) - np.median(escuros) < separacao_min:
        return np.zeros_like(cinza)
    return mascara


def linha_atravessada(mascara, frac_min=0.6, x0_frac=0.15, x1_frac=0.85):
    """Linha (y, em pixels da imagem) do centro da fita atravessada, ou None.

    mascara: imagem binaria do escuro (255 = escuro). Uma linha da imagem "e fita" se >= frac_min dos pixels
    entre x0_frac e x1_frac da largura sao escuros (a linha que o robo segue, em pe, nao chega perto disso).
    Fica o trecho mais grosso de linhas seguidas; a lente grande-angular curva a fita, entao mede-se no
    meio da imagem (o que importa para o centro do robo).
    """
    H, W = mascara.shape[:2]
    faixa = mascara[:, int(W * x0_frac):int(W * x1_frac)] > 0
    frac = faixa.mean(axis=1)
    cheias = frac >= frac_min
    melhor, inicio = None, None
    for y in range(H + 1):
        if y < H and cheias[y]:
            if inicio is None:
                inicio = y
        elif inicio is not None:
            if melhor is None or (y - inicio) > (melhor[1] - melhor[0]):
                melhor = (inicio, y)
            inicio = None
    if melhor is None or melhor[1] - melhor[0] < 2:
        return None
    # centro medido so no meio da imagem (+-10 %): a fita aparece em arco
    meio = mascara[max(0, melhor[0] - 15):min(H, melhor[1] + 15), int(W * 0.45):int(W * 0.55)] > 0
    linhas = np.flatnonzero(meio.mean(axis=1) >= 0.5)
    if linhas.size == 0:
        return 0.5 * (melhor[0] + melhor[1] - 1)
    return float(max(0, melhor[0] - 15) + 0.5 * (linhas[0] + linhas[-1]))


class Modelo(object):
    """d(y) = a + b / (y - c): distancia no chao (cm, a partir do eixo) da linha y da imagem."""

    def __init__(self, a, b, c, residuo_cm):
        self.a, self.b, self.c, self.residuo_cm = a, b, c, residuo_cm

    def distancia(self, y):
        return self.a + self.b / (float(y) - self.c)


def ajustar(pontos, altura):
    """pontos: lista de (y, distancia_cm). Retorna um Modelo, ou None com menos de 2 pontos.

    Com 2 pontos, so uma reta (aviso: extrapolar para a borda de baixo fica impreciso). Com 3 ou mais, procura
    c (a linha do horizonte, acima da imagem) e resolve a e b por minimos quadrados.
    """
    if len(pontos) < 2:
        return None
    ys = np.array([p[0] for p in pontos], dtype=np.float64)
    ds = np.array([p[1] for p in pontos], dtype=np.float64)
    if len(pontos) == 2:
        k = (ds[1] - ds[0]) / (ys[1] - ys[0])
        m = ds[0] - k * ys[0]
        return _Reta(k, m)
    melhor = None
    for c in np.linspace(-10.0 * altura, ys.min() - 1.0, 4000):
        x = 1.0 / (ys - c)
        A = np.vstack([np.ones_like(x), x]).T
        (a, b), _, _, _ = np.linalg.lstsq(A, ds, rcond=None)
        res = float(np.sqrt(np.mean((a + b * x - ds) ** 2)))
        if melhor is None or res < melhor[3]:
            melhor = (float(a), float(b), float(c), res)
    return Modelo(*melhor)


class _Reta(Modelo):
    def __init__(self, k, m):
        Modelo.__init__(self, 0.0, 0.0, 0.0, 0.0)
        self.k, self.m = k, m

    def distancia(self, y):
        return self.k * float(y) + self.m


def faixas(altura, inicio_roi, n_faixas):
    """[(indice, y_topo, y_base, y_centro)] das faixas do visao.py (0 = a de baixo)."""
    y0 = int(altura * inicio_roi)
    hf = max(1, (altura - y0) // n_faixas)
    saida = []
    for i in range(n_faixas):
        yb = altura - i * hf
        ya = max(y0, yb - hf)
        saida.append((i, ya, yb, 0.5 * (ya + yb)))
    return saida


def sugestoes(d_cega, d_gatilho_box, comprimento_cm, traseira_cm, box_cm):
    """Quanto andar depois de a linha sumir (avanco_cm) e depois de reconhecer o box (box_cm).

    Meta: robo centrado no box (mesma folga atras e na frente). O eixo fica a (box - comprimento)/2 + traseira
    da borda de entrada. traseira_cm = do eixo ate o ponto mais de tras do robo.
    """
    folga = 0.5 * (box_cm - comprimento_cm)
    eixo_dentro = folga + traseira_cm
    return {
        "folga_cm": folga,
        "eixo_dentro_cm": eixo_dentro,
        "avanco_cm": d_cega + eixo_dentro,
        "box_cm": d_gatilho_box + eixo_dentro,
    }
