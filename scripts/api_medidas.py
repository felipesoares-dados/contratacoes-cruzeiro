"""Métricas da API contadas só nos jogos em que a API realmente mediu.

Na Série A não há passes certos antes de setembro/2020 nem duelos de agosto a dezembro/2019: vêm vazios e virariam zero.
Regra: se numa partida ninguém tem valor numa métrica de volume, a partida fica sem dado nela. Usado por api_perfis.py e montar_base_jogadores.py.
"""
from pathlib import Path

import numpy as np
import pandas as pd

# métrica por 90 -> coluna da API; numa partida inteira o total nunca é zero, então zero = não medido
VOLUME = {"chutes_p90": "shots_total", "passes_decisivos_p90": "passes_key", "passes_p90": "passes_total", "desarmes_padj": "tackles_total",
          "interceptacoes_padj": "tackles_interceptions", "duelos_p90": "duels_total", "dribles_tentados_p90": "dribbles_attempts", "driblado_p90": "dribbles_past",
          "faltas_sofridas_p90": "fouls_drawn", "faltas_cometidas_p90": "fouls_committed"}
PCT = {"passes_certos_pct": ("passes_accuracy", "passes_total"), "duelos_ganhos_pct": ("duels_won", "duels_total"), "dribles_certos_pct": ("dribbles_success", "dribbles_attempts")}


def medidas(API: Path) -> pd.DataFrame:
    """Por jogador, liga e temporada: valor de cada métrica só nos jogos em que ela foi medida, e o peso (w_*)."""
    cols = sorted(set(VOLUME.values()) | {c for x in PCT.values() for c in x})
    j = pd.read_parquet(API / "jogadores_partida.parquet", columns=["fixture_id", "player_id", "games_minutes", "games_rating"] + cols)
    j = j[(j.games_minutes > 0) & (j.player_id != 0)].sort_values("games_minutes", ascending=False).drop_duplicates(["fixture_id", "player_id"])
    for c in cols:
        j[c] = pd.to_numeric(j[c], errors="coerce").fillna(0)
    ok = j.groupby("fixture_id")[cols].transform("sum") > 0
    j = j.merge(pd.read_parquet(API / "partidas.parquet", columns=["fixture_id", "liga_id", "temporada"]), on="fixture_id", how="left").set_index(j.index)
    a = {}
    for m, c in VOLUME.items():
        a[m], a[f"w_{m}"] = j[c].where(ok[c], 0), j.games_minutes.where(ok[c], 0)
    for m, (certo, total) in PCT.items():
        v = ok[certo] & ok[total]
        a[m], a[f"w_{m}"], a[f"min_{m}"] = j[certo].where(v, 0), j[total].where(v, 0), j.games_minutes.where(v, 0)
    a["w_nota"] = j.games_minutes.where(pd.to_numeric(j.games_rating, errors="coerce").fillna(0) > 0, 0)
    g = pd.DataFrame(a).groupby([j.player_id, j.liga_id, j.temporada]).sum()
    for m in VOLUME:
        g[m] = 90 * g[m] / g[f"w_{m}"].replace(0, np.nan)
    for m in PCT:
        g[m] = 100 * g[m] / g[f"w_{m}"].replace(0, np.nan)
    return g.reset_index()
