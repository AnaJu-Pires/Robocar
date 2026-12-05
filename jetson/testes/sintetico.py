"""Gerador de imagens sinteticas de pista (320x180, linha escura sobre fundo claro).

Imagens sinteticas pegam erros de logica; NAO substituem testes com a camera real na pista.
"""

import cv2
import numpy as np

from robocar import configuracao

W, H = 320, 180
CALIBRACAO = {"branco": 200.0, "preto": 40.0, "limiar": 120.0, "razao": 0.6}


class Cena(object):
    """Cena em float32; use .imagem() para obter o quadro uint8."""

    def __init__(self, brilho=200, ruido=6, gradiente=None, semente=0):
        rng = np.random.RandomState(semente)
        self.img = np.full((H, W), float(brilho), np.float32)
        if gradiente is not None:  # sombra: multiplica da esquerda (g0) para a direita (g1)
            self.img *= np.linspace(gradiente[0], gradiente[1], W, dtype=np.float32)[None, :]
        self.img += rng.normal(0, ruido, (H, W)).astype(np.float32)

    def linha(self, pontos, cor=40, espessura=12):
        pts = np.array(pontos, np.int32).reshape(-1, 1, 2)
        cv2.polylines(self.img, [pts], False, float(cor), espessura)
        return self

    def retangulo(self, p1, p2, cor=30):
        cv2.rectangle(self.img, p1, p2, float(cor), -1)
        return self

    def imagem(self):
        return np.clip(self.img, 0, 255).astype(np.uint8)


def vertical(x):
    return [(x, H), (x, 0)]


def curva(x0, x1, n=40):
    """Curva parabolica da base (x0, H) ate o topo (x1, 0)."""
    ys = np.linspace(H, 0, n)
    s = (H - ys) / H
    return list(zip(x0 + (x1 - x0) * s * s, ys))


# pista de casa (linha preta em fundo branco, com cruzamentos): os testes nao dependem do config.json da vez
# (05/12 ele foi para a pista da competicao: linha branca em fundo preto, sem cruzamentos)
CASA = {"visao": {"linha_clara": False, "limiar_modo": "local", "box_cheio_area_frac": 0.0, "box_preenchido_frac": 0.0,
                   "curva_deitada": False, "curva_deitada_sem_base": False,
                   "salto_quadro_frac": 0.0, "box_escuro_rel": 0.0},
        "controle": {"cruzamentos": True, "roda_dentro_min": 0.10, "roda_fora_max": 1.0, "busca_roda_dentro": -1.0,
                     "box_erro_max": 9.0,
                     "box_apos_busca_s": 0.0, "v_reta": 0.0, "prever_s": 0.0, "sev_decai": 0.0,
                     "busca_rampa": 0.0, "cruzamento_exige_continuacao": False,
                     "giro_pela_velocidade": False, "busca_inverter_s": 0.0,
                     "tempo_busca_s": 1.5, "freio_dentro_max_s": 0.0, "busca_borda_s": 0.0,
                     "frente_corta_de": 0.0, "readquirir_uma_faixa_quadros": 0,
                     "destravar_tranco_s": 0.0, "box_cheio_cm": 25.0, "quadro_ref_s": 0.0, "fora_saida_reta_s": 0.0, "fora_saida_cm_s": 0.0}}


def ajustes_casa(**extra):
    """CASA + ajustes por secao ({"visao": {...}, "controle": {...}})."""
    import copy
    a = copy.deepcopy(CASA)
    for secao, valores in extra.items():
        a.setdefault(secao, {}).update(valores)
    return a


def config(**ajustes_visao):
    return configuracao.carregar_config(ajustes=ajustes_casa(visao=ajustes_visao))
