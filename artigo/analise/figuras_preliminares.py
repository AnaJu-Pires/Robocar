"""Builds the PRELIMINARY figures from dados_docs.py (no CSV logs needed).

Run from the repository root:  python3 artigo/analise/figuras_preliminares.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dados_docs as d  # noqa: E402

SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "figuras")
plt.rcParams.update({"font.size": 8, "font.family": "serif", "axes.spines.top": False,
                     "axes.spines.right": False})
OK, FALHA, ZONA = "#2a6f97", "#c44536", "#6a994e"


def fig_u():
    fig, ax = plt.subplots(figsize=(3.4, 1.6))
    for i, (v, ok) in enumerate(sorted(d.U_REATIVO)):
        ax.plot(v, 1 if ok else 0, "o", ms=5, mfc="none" if not ok else OK,
                mec=OK if ok else FALHA, alpha=0.85)
    for v, ok in d.U_ZONA:
        ax.plot(v, 1.12, "s", ms=4, color=ZONA)
    ax.axvspan(83, 89, color="0.85", lw=0)
    ax.set_yticks([0, 1, 1.12])
    ax.set_yticklabels(["wrong branch", "recovered", "with zone"])
    ax.set_xlabel("U entry speed (cm/s, encoder, 0.3 s before loss)")
    ax.set_ylim(-0.3, 1.35)
    ax.text(0.01, 0.02, "PRELIMINARY (from test notes)", transform=ax.transAxes, fontsize=6, color="0.4")
    fig.tight_layout()
    fig.savefig(os.path.join(SAIDA, "u_entrada.pdf"))


def fig_voltas():
    fig, ax = plt.subplots(figsize=(3.4, 1.7))
    for i, (rot, t, z) in enumerate(d.VOLTAS):
        ax.bar(i, t, color=ZONA if z else OK, width=0.7)
    ax.set_ylim(30, 51)
    ax.set_ylabel("lap time (s)")
    ax.set_xticks(range(len(d.VOLTAS)))
    ax.set_xticklabels([str(i + 1) for i in range(len(d.VOLTAS))])
    ax.set_xlabel("completed lap (chronological)")
    ax.bar(0, 0, color=OK, label="reactive")
    ax.bar(0, 0, color=ZONA, label="position-indexed zones")
    ax.legend(frameon=False, fontsize=6, loc="upper right")
    ax.text(0.01, 0.02, "PRELIMINARY", transform=ax.transAxes, fontsize=6, color="0.4")
    fig.tight_layout()
    fig.savefig(os.path.join(SAIDA, "voltas.pdf"))


if __name__ == "__main__":
    os.makedirs(SAIDA, exist_ok=True)
    fig_u()
    fig_voltas()
    print("ok:", os.path.abspath(SAIDA))
