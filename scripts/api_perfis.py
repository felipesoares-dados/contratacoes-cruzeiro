"""Perfis por temporada a partir da API-Football: trata jogadores_partida, dá a função tática pelo grid e calcula por 90.

Etapas (cada uma conta o que mexeu, salvo em referencias/api_perfis_tratamento.csv):
  1. tira linhas sem minutos (relacionado que não entrou) e player_id 0 (jogador sem cadastro na API);
  2. duplicados (mesma partida, mesmo jogador): fica a linha com mais minutos;
  3. contagens vazias = 0 (a API só grava o que aconteceu); nota 0 vira vazio (não é nota, é falta de nota);
  4. função tática pelo grid da escalação (linha:coluna) e pela formação que o próprio grid desenha;
  5. jogos em que a API não mediu uma métrica ficam sem dado nela, não com zero (scripts/api_medidas.py);
  6. soma por jogador + liga + temporada; por 90; desarmes e interceptações ajustados pela posse do time (PAdj).

Saída: dados/tratados/api_perfis_temporada.parquet (1 linha por jogador, liga e temporada).
Uso: python -X utf8 scripts/api_perfis.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from api_medidas import PCT, VOLUME, medidas

PASTA = Path(__file__).resolve().parent.parent
API = PASTA / "dados" / "api_football"
SAIDA = PASTA / "dados" / "tratados" / "api_perfis_temporada.parquet"
REG = PASTA / "referencias" / "api_perfis_tratamento.csv"

CONTAGENS = ["shots_total", "shots_on", "goals_total", "goals_assists", "passes_total", "passes_key", "passes_certos",
             "tackles_total", "tackles_blocks", "tackles_interceptions", "duels_total", "duels_won", "dribbles_attempts",
             "dribbles_success", "dribbles_past", "fouls_drawn", "fouls_committed", "offsides", "goals_saves", "goals_conceded"]
NOMES = {"goals_total": "gols", "goals_assists": "assistencias", "shots_total": "chutes", "shots_on": "chutes_no_alvo",
         "passes_key": "passes_decisivos", "passes_total": "passes", "passes_certos": "passes_certos",
         "tackles_total": "desarmes", "tackles_interceptions": "interceptacoes", "tackles_blocks": "bloqueios",
         "duels_total": "duelos", "duels_won": "duelos_ganhos", "dribbles_attempts": "dribles_tentados",
         "dribbles_success": "dribles_certos", "dribbles_past": "driblado", "fouls_drawn": "faltas_sofridas",
         "fouls_committed": "faltas_cometidas", "offsides": "impedimentos", "goals_saves": "defesas", "goals_conceded": "gols_sofridos"}


def funcao(linhas: list[int], r: int, c: int) -> str | None:
    """linhas = jogadores por linha do grid (linha 1 = goleiro). Heurística para 7 funções."""
    if r < 1 or r > len(linhas):
        return None
    n, ultima, defesa = linhas[r - 1], len(linhas), linhas[1]
    ponta = c in (1, n)
    if r == 1:
        return "Goleiro"
    if r == 2:
        return "Lateral/Ala" if defesa >= 4 and ponta else "Zagueiro"
    if defesa == 3 and r == 3 and n >= 4 and ponta:
        return "Lateral/Ala"
    if r == ultima:
        return "Ponta" if n >= 3 and ponta else "Centroavante"
    if r == 3:                                             # primeira linha do meio
        if n == 4 and ponta and defesa == 4:
            return "Ponta"                                 # 4-4-2: meias abertos
        if n == 3 and ponta:
            return "Meia"                                  # 4-3-3: interiores
        if defesa == 3 and n == 5 and c in (2, 4):
            return "Meia"
        return "Volante"
    return "Ponta" if n >= 3 and ponta else "Meia"        # linhas entre o meio e o ataque


def funcoes_por_jogo(e: pd.DataFrame) -> pd.DataFrame:
    t = e[e.titular & e.grid.notna() & e.player_id.notna()].copy()
    t[["r", "c"]] = t.grid.str.split(":", expand=True).astype(int)
    forma = t.groupby(["fixture_id", "team_id"]).r.apply(lambda r: [int((r == k).sum()) for k in range(1, r.max() + 1)])
    t = t.join(forma.rename("linhas"), on=["fixture_id", "team_id"])
    t["funcao"] = [funcao(l, r, c) for l, r, c in zip(t.linhas, t.r, t.c)]
    t["formacao"] = t.linhas.map(lambda l: "-".join(map(str, l[1:])))
    t["player_id"] = t.player_id.astype("int64")
    return t[["fixture_id", "player_id", "funcao", "formacao"]]


def main() -> None:
    reg = []
    j = pd.read_parquet(API / "jogadores_partida.parquet")
    reg.append(("linhas recebidas", len(j)))
    sem_min = j.games_minutes.isna() | (j.games_minutes <= 0)
    reg.append(("sem minutos (não entrou)", int(sem_min.sum())))
    j = j[~sem_min]
    reg.append(("player_id 0 (sem cadastro)", int((j.player_id == 0).sum())))
    j = j[j.player_id != 0]
    antes = len(j)
    j = j.sort_values("games_minutes", ascending=False).drop_duplicates(["fixture_id", "player_id"])
    reg.append(("duplicados (partida + jogador)", antes - len(j)))

    j["passes_certos"] = pd.to_numeric(j.passes_accuracy, errors="coerce")
    j["nota"] = pd.to_numeric(j.games_rating, errors="coerce")
    reg.append(("nota 0 (vira vazio)", int((j.nota == 0).sum())))
    j.loc[j.nota == 0, "nota"] = np.nan
    j[CONTAGENS] = j[CONTAGENS].fillna(0)
    j["cartoes"] = j.cards_yellow + j.cards_red

    p = pd.read_parquet(API / "partidas.parquet")[["fixture_id", "liga_id", "liga", "pais", "temporada"]]
    s = pd.read_parquet(API / "estatisticas_time.parquet")[["fixture_id", "team_id", "Ball Possession"]]
    s["posse"] = pd.to_numeric(s["Ball Possession"].str.rstrip("%"), errors="coerce")
    j = j.merge(p, on="fixture_id").merge(s[["fixture_id", "team_id", "posse"]], on=["fixture_id", "team_id"], how="left")
    j = j.merge(funcoes_por_jogo(pd.read_parquet(API / "escalacoes.parquet")), on=["fixture_id", "player_id"], how="left")
    reg.append(("linhas tratadas", len(j)))
    reg.append(("% dos titulares com função pelo grid", round(100 * j[~j.games_substitute].funcao.notna().mean(), 1)))

    # posse do adversário ponderada pelos minutos, para o ajuste de ações defensivas
    j["min_posse"] = j.games_minutes * j.posse
    j["min_com_posse"] = j.games_minutes.where(j.posse.notna(), 0)
    j["min_nota"] = j.games_minutes.where(j.nota.notna(), 0)
    j["nota_x_min"] = (j.nota * j.games_minutes).fillna(0)
    j["titular"] = ~j.games_substitute

    chave = ["player_id", "liga_id", "liga", "pais", "temporada"]
    g = j.groupby(chave)
    a = g[CONTAGENS + ["games_minutes", "cartoes", "min_posse", "min_com_posse", "min_nota", "nota_x_min"]].sum()
    a["jogos"] = g.size()
    a["titular_em"] = g.titular.sum()
    a["jogador"] = g.player.agg(lambda x: x.value_counts().index[0])
    a["time"] = j.groupby(chave + ["team"]).games_minutes.sum().reset_index().sort_values("games_minutes").groupby(chave).team.last()
    fm = j.dropna(subset=["funcao"]).groupby(chave + ["funcao"]).games_minutes.sum().reset_index()
    fm = fm.sort_values("games_minutes").groupby(chave)
    a["funcao"] = fm.funcao.last()
    a["pct_na_funcao"] = (fm.games_minutes.last() / fm.games_minutes.sum()).round(2)
    a["posicao_api"] = g.games_position.agg(lambda x: x.value_counts().index[0] if x.notna().any() else None)
    a = a.reset_index().rename(columns={"games_minutes": "minutos", **NOMES})

    m90 = a.minutos / 90
    for c in ["gols", "assistencias", "chutes", "chutes_no_alvo", "passes_decisivos", "passes", "desarmes", "interceptacoes",
              "bloqueios", "duelos", "dribles_tentados", "dribles_certos", "driblado", "faltas_sofridas", "faltas_cometidas", "defesas", "gols_sofridos"]:
        a[f"{c}_p90"] = a[c] / m90
    posse = (a.min_posse / a.min_com_posse.replace(0, np.nan)).clip(20, 80)
    a["posse_media"] = posse.round(1)
    fator = 50 / (100 - posse.fillna(50))                  # mais posse = menos bola para defender
    for c in ["desarmes", "interceptacoes"]:
        a[f"{c}_padj"] = a[f"{c}_p90"] * fator
    a["passes_certos_pct"] = 100 * a.passes_certos / a.passes.replace(0, np.nan)
    a["duelos_ganhos_pct"] = 100 * a.duelos_ganhos / a.duelos.replace(0, np.nan)
    a["dribles_certos_pct"] = 100 * a.dribles_certos / a.dribles_tentados.replace(0, np.nan)
    a["nota"] = a.nota_x_min / a.min_nota.replace(0, np.nan)
    # jogos em que a API não mediu a métrica não contam como zero; com menos da metade dos minutos medidos, a métrica fica vazia
    md = a[["player_id", "liga_id", "temporada"]].merge(medidas(API), on=["player_id", "liga_id", "temporada"], how="left", validate="one_to_one")
    for m in [*VOLUME, *PCT]:
        v = md[m].to_numpy(dtype=float) * (fator.to_numpy(dtype=float) if m.endswith("_padj") else 1)
        medido = md[f"min_{m}" if m in PCT else f"w_{m}"].to_numpy(dtype=float) >= 0.5 * a.minutos.to_numpy(dtype=float)
        reg.append((f"{m}: jogador-temporadas sem medição suficiente (vira vazio)", int((~medido).sum())))
        a[m] = np.where(medido, v, np.nan)
    a = a.drop(columns=["min_posse", "min_com_posse", "min_nota", "nota_x_min"])

    jt = pd.read_parquet(API / "jogadores_temporada.parquet")[["id", "nascimento", "nationality", "height"]]
    jt = jt.dropna(subset=["nascimento"]).drop_duplicates("id").rename(columns={"id": "player_id", "nationality": "nacionalidade"})
    jt["altura_cm"] = pd.to_numeric(jt.height.astype(str).str.extract(r"(\d+)")[0], errors="coerce")
    a = a.merge(jt.drop(columns="height"), on="player_id", how="left")
    a["idade_hoje"] = ((pd.Timestamp("2026-12-19") - pd.to_datetime(a.nascimento, errors="coerce")).dt.days / 365.25).round(1)

    for c in a.select_dtypes("float64").columns:
        a[c] = a[c].astype("float32")
    for c in ["liga", "pais", "funcao", "posicao_api", "nacionalidade", "time"]:
        a[c] = a[c].astype("category")
    a.to_parquet(SAIDA, compression="zstd", compression_level=19, index=False)
    volta = pd.read_parquet(SAIDA)
    assert len(volta) == len(a), "parquet não confere"
    reg.append(("jogador-temporada (saída)", len(a)))
    reg.append(("com 900+ minutos", int((a.minutos >= 900).sum())))
    pd.DataFrame(reg, columns=["etapa", "valor"]).to_csv(REG, index=False, encoding="utf-8")
    print(pd.DataFrame(reg, columns=["etapa", "valor"]).to_string(index=False))
    print(f"salvo {SAIDA.name}: {SAIDA.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
