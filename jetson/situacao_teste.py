"""Mostra o andamento de um teste controlado (D-108) sem dizer a condicao de nenhuma corrida.  make teste-situacao

O tempo na reta (D-117) so aparece em teste de uma condicao com "reta" na definicao: nos outros, revelaria a condicao."""

import os
import sys

from robocar import experimento


def velocidade(exp):
    reta = exp.d.get("reta")
    if not reta or len(exp.d["condicoes"]) != 1:
        return
    tempos = []
    for x in experimento.tabela_corridas(exp.eventos):
        s = experimento.tempo_no_trecho(os.path.join(exp.pasta, "corridas", "L%03d.csv" % x["largada"]),
                                        reta["de_cm"], reta["ate_cm"]) if x["status"] == experimento.FEITA else None
        if s is not None:
            tempos.append((x["largada"], s))
    if not tempos:
        return
    print()
    print("TEMPO NA RETA: " + "   ".join("largada %d: %.2f s" % p for p in tempos[-6:]))
    ult = sorted(s for _, s in tempos[-3:])
    if len(ult) < 3:
        print("Faltam %d largadas para avaliar." % (3 - len(ult)))
        return
    m = ult[1]
    nota = "BOA" if m <= reta["boa_ate_s"] else "UM POUCO LENTA" if m <= reta["fraca_ate_s"] else "LENTA"
    print("VELOCIDADE %s: %.2f s no meio das 3 ultimas (boa ate %.2f, lenta acima de %.2f)." % (
        nota, m, reta["boa_ate_s"], reta["fraca_ate_s"]))


def main(argv=None):
    nome = (argv or sys.argv[1:] or [""])[0]
    if not nome or not os.path.exists(os.path.join(experimento.PASTA_RESULTADOS, nome, "eventos.jsonl")):
        print("Nenhuma corrida de '%s' ainda." % nome)
        return 0
    try:
        exp = experimento.Experimento(nome, versao=None)
    except ValueError as e:
        print("ERRO:", e)
        return 2
    print(exp.andamento())
    print("%-8s %-20s %8s %8s  %-13s %s" % ("largada", "hora", "tempo s", "dist cm", "situacao", "parou por"))
    for x in experimento.tabela_corridas(exp.eventos)[-25:]:
        print("%-8d %-20s %8s %8s  %-13s %s" % (x["largada"], x["hora"], x["duracao_s"], x["dist_cm"], x["status"],
                                                x["motivo"]))
    velocidade(exp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
