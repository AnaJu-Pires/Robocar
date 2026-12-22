"""Calibracao automatica com o robo parado esperando a largada (05/12/2026, D-062). Sem teclado nem SSH.

Na competicao o cabo de rede e o teclado saem antes da largada: nao da para rodar o make calibrar-auto no lugar.
Parado no ponto de largada a camera ja ve a linha e o chao: a cada 'periodo_s' o Otsu dos ultimos quadros
(a mesma conta do calibrar.py) da branco e preto; se a separacao for boa, o detector passa a usar essa razao.
Sem linha e chao bem separados (mao na frente, robo fora da pista), mantem a calibracao anterior.
"""

import collections

import cv2
import numpy as np

SEPARACAO_MIN = 25.0


def otsu_branco_preto(pixels):
    t, _ = cv2.threshold(pixels, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    claros, escuros = pixels[pixels > t], pixels[pixels <= t]
    if claros.size < 0.05 * pixels.size or escuros.size < 0.01 * pixels.size:
        return None
    branco, preto = float(np.median(claros)), float(np.median(escuros))
    if branco - preto < SEPARACAO_MIN:
        return None
    return branco, preto


class CalibradorParado(object):

    def __init__(self, periodo_s=1.0, quadros=15):
        self.periodo_s = float(periodo_s)
        self.rois = collections.deque(maxlen=int(quadros))
        self.t_ult = None
        self.ultimo = None          # (branco, preto) da ultima calibracao aceita
        self.t_aceita = None        # quando ela foi aceita

    def limpar(self):
        self.rois.clear()

    def atualizar(self, t, roi):
        """roi: regiao analisada, ja como a visao a ve (invertida se a linha e clara). Retorna (branco, preto)
        quando acabou de calibrar, senao None."""
        self.rois.append(roi[::2, ::2].copy())
        if self.t_ult is not None and t - self.t_ult < self.periodo_s:
            return None
        self.t_ult = t
        res = [r for r in (otsu_branco_preto(x) for x in self.rois) if r is not None]
        if len(res) < max(3, len(self.rois) // 2):
            return None
        self.ultimo = (float(np.median([r[0] for r in res])), float(np.median([r[1] for r in res])))
        self.t_aceita = t
        return self.ultimo

    def recente(self, t, max_s=2.5):
        """Calibrou ha pouco, isto e, com o que a camera ve agora (D-108: so larga o teste assim)."""
        return self.t_aceita is not None and t - self.t_aceita <= max_s
