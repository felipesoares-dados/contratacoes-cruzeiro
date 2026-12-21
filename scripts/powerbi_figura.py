"""Desenha o radar + curvas do Passo 12 para o visual de Python do Power BI (roda no ambiente machine_learning).

Uso: python powerbi_figura.py <idx_a> <idx_b> <parecido ou -> <saida.png>
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "notebooks"))
from src import gemeos as gm  # noqa: E402

ia, ib, par, saida = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
if ia < 0 or ib < 0:
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(16, 3)); fig.text(0.5, 0.5, "Escolha um jogador A e um jogador B nas listas acima.", ha="center", fontsize=18)
    fig.savefig(saida, dpi=110, facecolor="white"); sys.exit(0)
fig = gm.figura_comparacao(gm.carregar_base(), ia, ib, gm.METRICAS, None if par == "-" else float(par))
fig.savefig(saida, dpi=110, bbox_inches="tight", pad_inches=0.05, facecolor="white")
