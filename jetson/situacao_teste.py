"""Mostra o andamento de um teste controlado (D-108) sem dizer a condicao de nenhuma corrida.  make teste-situacao"""

import os
import sys

from robocar import experimento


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
    return 0


if __name__ == "__main__":
    sys.exit(main())
