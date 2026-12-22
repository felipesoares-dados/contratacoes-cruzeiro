"""Desenha o radar + curvas para os visuais de Python do Power BI (roda no ambiente machine_learning).

Página 2 (gêmeos):  python powerbi_figura.py <idx_a> <idx_b> <parecido ou -> <saida.png>          idx = linha da gemeos_base
Página 3 (comparar): python powerbi_figura.py jogadores <id_a> <anos_a> <id_b> <anos_b> <saida.png>   anos = "todas" ou "2025,2026"
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "notebooks"))
from src import gemeos as gm  # noqa: E402

saida = sys.argv[-1]


def aviso(texto):
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(16, 3)); fig.text(0.5, 0.5, texto, ha="center", va="center", fontsize=18)
    fig.savefig(saida, dpi=110, facecolor="white"); sys.exit(0)


if sys.argv[1] == "jogadores":
    from src import comparar as cp
    a, anos_a, b, anos_b = int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5]
    if a < 0 or b < 0:
        aviso("Escolha o jogador A e o jogador B nas listas acima.\nSe já escolheu, limpe o filtro de temporada: ele não tem dados naquele ano.")
    lista = lambda t: None if t == "todas" else [int(x) for x in t.split(",")]
    base, ia, ib = cp.preparar(cp.carregar_temporadas(), a, b, lista(anos_a), lista(anos_b))
    fig = gm.figura_comparacao(base, ia, ib, gm.METRICAS)
    falta = cp._lacunas(base.loc[ia], base.loc[ib])
    if falta:
        fig.text(0.5, -0.004, falta, ha="center", fontsize=9, color=gm.TEXTO_FRACO)
else:
    ia, ib, par = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    if ia < 0 or ib < 0:
        aviso("Escolha um jogador e um gêmeo nas listas acima.")
    fig = gm.figura_comparacao(gm.carregar_base(), ia, ib, gm.METRICAS, None if par == "-" else float(par))
fig.savefig(saida, dpi=110, bbox_inches="tight", pad_inches=0.05, facecolor="white")
