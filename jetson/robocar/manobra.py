"""Sequencia de manobras por tempo (teste de movimento pela Jetson). Sem E/S.

Cada etapa e (nome, esq, dir, duracao_s), com esq/dir em [-1, 1] como no controle.
Os valores padrao vieram do teste so com a ESP32 (firmware/teste_movimento, 21/11/2026):
giro de 360 graus no lugar = 0,6 por 2,0 s.
"""

VEL_RETA = 0.4
TEMPO_RETA_S = 1.5
VEL_GIRO = 0.6
TEMPO_GIRO_S = 2.0
PAUSA_S = 0.8
TEMPO_LADO_S = 2.0

# o que olhar em cada etapa do teste dos lados (--lados), com as RODAS NO AR e o robo visto POR TRAS
# (camera apontando para longe de voce)
AVISOS = {
    "SO_ESQ": "AGORA: deve girar SO a roda ESQUERDA, para a frente.",
    "SO_DIR": "AGORA: deve girar SO a roda DIREITA, para a frente.",
    "GIRO_D": "AGORA: giro para a DIREITA (esquerda para a frente, direita para tras).",
}


def criar_sequencia(vel=VEL_RETA, tempo=TEMPO_RETA_S, vel_giro=VEL_GIRO, tempo_giro=TEMPO_GIRO_S,
                    pausa=PAUSA_S):
    """Frente -> pausa -> giro no lugar para a direita -> pausa -> re -> pausa."""
    return [
        ("FRENTE", vel, vel, tempo),
        ("PAUSA", 0.0, 0.0, pausa),
        ("GIRO", vel_giro, -vel_giro, tempo_giro),
        ("PAUSA", 0.0, 0.0, pausa),
        ("RE", -vel, -vel, tempo),
        ("PAUSA", 0.0, 0.0, pausa),
    ]


def criar_sequencia_lados(vel=VEL_RETA, tempo=TEMPO_LADO_S, pausa=PAUSA_S):
    """Teste dos lados (29/11/2026): so a roda esquerda, so a direita e giro para a direita. Confere se o
    comando de cada lado chega no motor daquele lado (senao: esp32.trocar_motores = true)."""
    return [
        ("PAUSA", 0.0, 0.0, pausa),
        ("SO_ESQ", vel, 0.0, tempo),
        ("PAUSA", 0.0, 0.0, 2 * pausa),
        ("SO_DIR", 0.0, vel, tempo),
        ("PAUSA", 0.0, 0.0, 2 * pausa),
        ("GIRO_D", vel, -vel, tempo),
        ("PAUSA", 0.0, 0.0, pausa),
    ]


def duracao_total(sequencia):
    return sum(etapa[3] for etapa in sequencia)


def comando_em(sequencia, t):
    """Tempo t (s desde a largada) -> (indice, nome, esq, dir), ou None quando a sequencia acabou."""
    if t < 0:
        return None
    inicio = 0.0
    for i, (nome, esq, dir_, duracao) in enumerate(sequencia):
        if t < inicio + duracao:
            return i, nome, esq, dir_
        inicio += duracao
    return None
