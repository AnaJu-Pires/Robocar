"""Bateria LiPo 3S (logica pura): porcentagem estimada e quando desligar a Jetson.

A ESP32 mede a bateria (divisor 220k/47k no GPIO36) e manda na telemetria. Ela mesma, abaixo de 9,6 V
(3,2 V/celula) por 2 s, entra em FALHA_BATERIA e corta os motores. Mas a Jetson continuaria ligada,
puxando ~1 A da bateria ate ela passar abaixo de 9 V (3,0 V/celula, o que estraga a LiPo). Por isso,
com FALHA_BATERIA por 'desligar_jetson_s', o seguir_linha.py desliga a Jetson (D-041).
"""

from . import protocolo

# LiPo em repouso: volts por celula -> % (tabela usual de LiPo; com o motor puxando, a tensao cai e a % mente)
_TABELA = [(3.30, 0), (3.50, 5), (3.60, 10), (3.65, 20), (3.70, 30), (3.75, 40), (3.80, 50),
           (3.85, 60), (3.90, 65), (4.00, 80), (4.10, 90), (4.20, 100)]
VBAT_MINIMA_VALIDA = 5.0   # abaixo disso: sem bateria (bancada pelo USB), igual ao firmware


def percentual_lipo(vbat_v, celulas=3):
    """% estimada (0-100) ou None se nao ha bateria ligada."""
    if vbat_v is None or vbat_v < VBAT_MINIMA_VALIDA:
        return None
    v = vbat_v / float(celulas)
    if v <= _TABELA[0][0]:
        return 0
    for (v0, p0), (v1, p1) in zip(_TABELA[:-1], _TABELA[1:]):
        if v <= v1:
            return int(round(p0 + (p1 - p0) * (v - v0) / (v1 - v0)))
    return 100


def texto_bateria(tel):
    if not tel or tel.get("vbat") is None or tel["vbat"] < VBAT_MINIMA_VALIDA:
        return "sem bateria (so USB)"
    p = percentual_lipo(tel["vbat"])
    baixa = " BAIXA" if tel.get("flags", 0) & protocolo.FLAG_BATERIA_BAIXA else ""
    return "%.2f V ~%d%%%s" % (tel["vbat"], p, baixa)


class VigiaBateria(object):
    """atualizar(t, tel) -> None | "aviso" (bateria baixa, uma vez) | "desligar" (FALHA_BATERIA ha tempo)."""

    def __init__(self, desligar_jetson_s):
        self.desligar_jetson_s = float(desligar_jetson_s)
        self.t_falha = None
        self.avisou = False

    def atualizar(self, t, tel):
        if not tel:
            return None
        if tel.get("estado") == protocolo.FALHA_BATERIA:
            if self.t_falha is None:
                self.t_falha = t
            if self.desligar_jetson_s > 0 and t - self.t_falha >= self.desligar_jetson_s:
                return "desligar"
        else:
            self.t_falha = None
        if not self.avisou and tel.get("flags", 0) & protocolo.FLAG_BATERIA_BAIXA:
            self.avisou = True
            return "aviso"
        return None
