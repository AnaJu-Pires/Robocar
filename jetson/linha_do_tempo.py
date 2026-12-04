"""Linha do tempo das decisoes de cada volta, a partir do log CSV do make carro. Nao precisa do robo. D-058.

  make decisoes                       # ultimo log em dados/logs/
  make decisoes LOG=dados/logs/x.csv

Para cada volta: cada mudanca de estado com o instante, a distancia andada, o que a camera via (erro perto e longe:
-1 = linha toda a esquerda, 0 = no meio, +1 = toda a direita) e por que o robo decidiu aquilo. Avisa quando perto
e longe discordam (sinal de que uma das faixas pegou outra coisa: braco de cruzamento, outra parte da pista).
"""

import argparse
import csv
import glob
import os
import sys

from robocar import configuracao

DISCORDA = 0.4   # |erro perto - erro longe| acima disso: as faixas estao vendo coisas diferentes


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _lado(v):
    if v is None:
        return "?"
    return "meio" if abs(v) < 0.15 else ("direita" if v > 0 else "esquerda")


def _visto(x):
    e, l, n = _f(x["erro"]), _f(x["erro_longe"]), x.get("n_validos", "?")
    if e is None:
        return "sem linha"
    texto = "perto %+.2f (%s), longe %+.2f (%s), %s faixa(s)" % (e, _lado(e), l, _lado(l), n)
    if l is not None and abs(e - l) > DISCORDA:
        texto += "  << perto e longe DISCORDAM"
    return texto


def explicar(ant, x, cruzamentos=True, continuou=None):
    """Frase para a mudanca de estado ant -> x. cruzamentos false (pista sem cruzamentos): a linha deitada na
    imagem e so curva fechada, nunca "cruzamento" (controle.cruzamentos, D-061). continuou: a camera viu a linha
    continuar acima da faixa larga pouco antes (coluna cruz_continua, D-071); None = log sem a coluna."""
    de, para = ant["estado"], x["estado"]
    cz = cruzamentos and x.get("cruzamento") in ("1", "True") and continuou is not False
    box = x.get("box") in ("1", "True")
    if para == "SEGUINDO" and de == "AGUARDANDO":
        return "LARGADA: " + _visto(x)
    if para == "AVANCANDO":
        if x.get("box_cheio") in ("1", "True") or de == "BUSCANDO":
            return "ENTRADA DO BOX: box preenchido (mancha branca macica) a frente: segue ate parar (box_cheio_cm)"
        if box:
            return "ENTRADA DO BOX: segue reto sem olhar a linha ate parar (box_cm)"
        if cz:
            return "linha sumiu num CRUZAMENTO vindo reto: segue reto (avanco_cm) esperando a linha voltar a frente"
        return "linha sumiu indo reto: segue reto (fim da linha / box sem contorno)"
    if para == "BUSCANDO" and de == "AVANCANDO":
        lado = "direita" if (_f(x["esq"]) or 0) > (_f(x["dir"]) or 0) else "esquerda"   # D-076: as duas rodas >= 0 na busca
        return "seguindo reto, viu a linha de um lado (era curva): GIRA para a %s (D-065)" % lado
    ea, ex = _f(ant.get("erro")), _f(x.get("erro"))
    if para == "BUSCANDO" and de == "SEGUINDO" and ea is not None and ex is not None and ea * ex < 0 \
            and abs(ex - ea) >= 0.6:
        return ("LINHA VIZINHA ignorada: a linha pulou de %+.2f para %+.2f num quadro (outro trecho da pista); continua "
                "girando para a %s (D-077)" % (ea, ex, "direita" if ea > 0 else "esquerda"))
    if para == "BUSCANDO":
        lado = "direita" if (_f(x["esq"]) or 0) > (_f(x["dir"]) or 0) else "esquerda"   # D-076: as duas rodas >= 0 na busca
        motivo = "num cruzamento, mas vinha virando" if cz else "numa curva"
        return "linha sumiu %s: GIRA para a %s (ultimo lado em que a viu)" % (motivo, lado)
    if para == "SEGUINDO":
        return "voltou a SEGUIR: " + _visto(x)
    if para == "PARADO":
        return "PAROU"
    if para == "AGUARDANDO":
        return "desarmou"
    return ""


def resumo_volta(volta, termino="nao parou (desarmado ou log cortado)"):
    """Uma linha por volta, para comparar ajustes: tempo, distancia, velocidade media, buscas e como terminou."""
    t0 = _f(volta[1]["t"])
    fim = next((x for x in volta[1:] if x["estado"] in ("PARADO", "AGUARDANDO")), volta[-1])
    dur = _f(fim["t"]) - t0
    dist = _f(fim.get("dist_cm"))
    buscas = sum(1 for a, b in zip(volta, volta[1:]) if b["estado"] == "BUSCANDO" and a["estado"] != "BUSCANDO")
    t_busca = sum(_f(b["t"]) - _f(a["t"]) for a, b in zip(volta, volta[1:]) if a["estado"] == "BUSCANDO")
    t_trav = 0.0
    for a, b in zip(volta, volta[1:]):
        if (_f(a.get("destravar")) or 0) > 0:
            t_trav += _f(b["t"]) - _f(a["t"])
    t_parado = _tempo_imagem_parada(volta)
    seg = [x for x in volta if x["estado"] == "SEGUINDO"]
    vels = [_f(x["v"]) for x in seg if _f(x["v"]) is not None]
    retas = [x.get("reta") for x in seg if x.get("reta") not in (None, "")]
    reta = (", reta confirmada %.0f %% do tempo seguindo (v max %.2f)" % (
        100.0 * sum(1 for r in retas if r in ("1", "True")) / len(retas), max(vels) if vels else 0.0)) if retas else ""
    return ("--- RESUMO: %.1f s, %s, velocidade media %s, perdeu a linha %d vez(es) (%.1f s girando), %.1f s "
            "com roda travando, %.1f s TRAVADO virando (imagem parada), v comandada media %.2f%s, terminou: %s" % (
                dur, "?" if dist is None else "%.0f cm" % dist,
                "?" if not dist or dur <= 0 else "%.0f cm/s" % (dist / dur), buscas, t_busca, t_trav, t_parado,
                sum(vels) / len(vels) if vels else 0.0, reta, termino))


def _tempo_imagem_parada(volta, tol=0.02, minimo=0.5):
    """D-074: tempo seguindo e virando forte (rodas diferentes em >= 0,3) com o erro de perto parado (ate tol) por
    trechos de >= minimo s: o robo travado na curva (05/12 16:05: 15 s assim, fotos iguais). D-075: numa curva de raio
    constante o erro de perto tambem fica parado; exige o de longe parado tambem (13:58: andando, ele variou 0,03)."""
    total, ini, ref, ult = 0.0, None, None, None
    for x in volta:
        e, t = _f(x.get("erro")), _f(x["t"])
        el = _f(x.get("erro_longe"))
        el = e if el is None else el
        virando = (x["estado"] == "SEGUINDO" and e is not None
                   and abs((_f(x.get("esq")) or 0) - (_f(x.get("dir")) or 0)) >= 0.3)
        if virando and ref is not None and abs(e - ref[0]) <= tol and abs(el - ref[1]) <= tol:
            ult = t
            continue
        if ini is not None and ult is not None and ult - ini >= minimo:
            total += ult - ini
        ini, ref, ult = (t, (e, el), None) if virando else (None, None, None)
    if ini is not None and ult is not None and ult - ini >= minimo:
        total += ult - ini
    return total


def voltas(linhas):
    atual = None
    for ant, x in zip(linhas, linhas[1:]):
        if ant["estado"] == "AGUARDANDO" and x["estado"] != "AGUARDANDO":
            atual = [ant]
        if atual is not None:
            atual.append(x)
            if x["estado"] == "AGUARDANDO":
                yield atual
                atual = None
    if atual:
        yield atual


def resumir(arquivo, saida=print, cruzamentos=None):
    if cruzamentos is None:
        try:
            cruzamentos = bool(configuracao.carregar_config()["controle"].get("cruzamentos", True))
        except Exception:                    # config com erro: a linha do tempo sai mesmo assim
            cruzamentos = True
    with open(arquivo) as f:
        linhas = list(csv.DictReader(f))
    if not linhas:
        saida("Log vazio.")
        return 0
    n = 0
    for volta in voltas(linhas):
        t0 = _f(volta[1]["t"])
        if len(volta) < 4:          # largada desfeita na hora
            continue
        n += 1
        saida("\n=== VOLTA %d ===" % n)
        termino = "nao parou (desarmado ou log cortado)"
        avanco = None                        # motivo do AVANCANDO em curso: "box", "cruzamento" ou "reto"
        t_cont = None                        # ultima vez que a linha continuou acima de uma faixa larga (D-071)
        tem_coluna = volta[1].get("cruz_continua") not in (None, "")
        for ant, x in zip(volta, volta[1:]):
            if x.get("cruz_continua") in ("1", "True"):
                t_cont = _f(x["t"])
            if x["estado"] == ant["estado"]:
                continue
            continuou = (t_cont is not None and _f(x["t"]) - t_cont <= 0.8) if tem_coluna else None
            frase = explicar(ant, x, cruzamentos, continuou)
            if x["estado"] == "AVANCANDO":
                avanco = "box" if frase.startswith("ENTRADA") else ("cruzamento" if "CRUZAMENTO" in frase else "reto")
            elif ant["estado"] == "AVANCANDO" and x["estado"] == "SEGUINDO" and avanco == "box":
                frase = "BOX FALSO (a linha continuou no centro): " + frase
            elif x["estado"] == "PARADO":
                frase = {"box": "PAROU NO BOX (andou box_cm)",
                         "cruzamento": "PAROU: seguiu reto depois do cruzamento e a linha nao voltou (avanco_cm)",
                         "reto": "PAROU: fim da linha (andou avanco_cm)"}.get(avanco, "PAROU")
                if ant["estado"] == "BUSCANDO":
                    frase = "PAROU: linha perdida (girou tempo_busca_s sem achar)"
                termino = frase
            if x["estado"] != "AVANCANDO" and ant["estado"] != "AVANCANDO":
                avanco = None
            dist = _f(x.get("dist_cm"))
            saida("%6.2f s %6s  %-10s -> %-10s %s" % (
                _f(x["t"]) - t0, "" if dist is None else "%.0fcm" % dist, ant["estado"], x["estado"], frase))
        saida(resumo_volta(volta, termino))
    if n == 0:
        saida("Nenhuma volta neste log.")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Linha do tempo das decisoes - Robocar Blitz")
    ap.add_argument("log", nargs="?", help="CSV do make carro (padrao: o mais recente em dados/logs/)")
    args = ap.parse_args(argv)
    arquivo = args.log
    if not arquivo:
        logs = sorted(glob.glob(os.path.join(configuracao.PASTA_DADOS, "logs", "*.csv")))
        if not logs:
            print("Nenhum log em dados/logs/. Rode make carro antes.")
            return 1
        arquivo = logs[-1]
    print("Log:", arquivo)
    return resumir(arquivo)


if __name__ == "__main__":
    sys.exit(main())
