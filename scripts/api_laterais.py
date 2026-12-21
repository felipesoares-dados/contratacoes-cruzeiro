"""Laterais e alas a partir da API-Football (escalações com posição no campo + estatísticas por jogo).

Função de cada titular pela grade da escalação (grid "linha:coluna"):
  - linha de 4 (formação começa com 4): linha 2, colunas das pontas = LATERAL
  - linha de 5 (começa com 5): linha 2, pontas = ALA
  - linha de 3 (começa com 3) e meio com 4+ jogadores: linha 3, pontas = ALA
Só entram os jogos em que o jogador começou numa dessas funções (os minutos dele naquele jogo).

Ações defensivas ajustadas pela posse (PAdj): valor x 50 / (100 - posse do time no jogo).
Time que fica muito com a bola tem menos chance de defender; o ajuste põe todos numa base de 50% de posse.

Uso: python -X utf8 scripts/api_laterais.py   (lê os arquivos brutos; pode rodar com a coleta em andamento)
"""
from __future__ import annotations

import glob
import gzip
import json
from pathlib import Path

import pandas as pd

PASTA = Path(__file__).resolve().parents[1]
RAW = PASTA / "dados" / "brutos" / "api_football" / "raw" / "fixtures"
SAIDA = PASTA / "dados" / "tratados" / "api_laterais_jogo.parquet"
MIN_MINUTOS = 900


def funcao(formacao: str | None, grid: str | None) -> str | None:
    if not formacao or not grid:
        return None
    try:
        linhas = [1] + [int(x) for x in formacao.split("-")]
        r, c = (int(x) for x in grid.split(":"))
    except ValueError:
        return None
    if r < 1 or r > len(linhas):
        return None
    n = linhas[r - 1]                                   # linha 1 = goleiro; linha r tem linhas[r-1] jogadores
    ponta = c in (1, n)
    if linhas[1] == 4 and r == 2 and ponta:
        return "Lateral"
    if linhas[1] == 5 and r == 2 and ponta:
        return "Ala"
    if linhas[1] == 3 and r == 3 and n >= 4 and ponta:
        return "Ala"
    return None


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def ler() -> pd.DataFrame:
    linhas = []
    for f in sorted(glob.glob(str(RAW / "ids-*.json.gz"))):
        try:
            d = json.load(gzip.open(f))
        except (OSError, EOFError, json.JSONDecodeError):
            continue                                   # arquivo sendo gravado pela coleta: pula
        for x in d.get("response", []):
            lg, fx = x["league"], x["fixture"]
            posse = {}
            for tm in x.get("statistics", []):
                for s in tm.get("statistics", []):
                    if s["type"] == "Ball Possession" and s["value"]:
                        posse[tm["team"]["id"]] = num(str(s["value"]).rstrip("%"))
            titular = {}
            for lu in x.get("lineups", []):
                for p in lu.get("startXI", []):
                    titular[p["player"]["id"]] = (funcao(lu.get("formation"), p["player"].get("grid")), lu.get("formation"),
                                                  p["player"].get("grid"), (lu.get("coach") or {}).get("name"))
            for tm in x.get("players", []):
                for pl in tm.get("players", []):
                    pid = pl["player"]["id"]
                    if pid not in titular or titular[pid][0] is None:
                        continue
                    st = pl["statistics"][0]
                    mins = num(st["games"]["minutes"])
                    if mins <= 0:
                        continue
                    f_, form, grid, tec = titular[pid]
                    linhas.append({
                        "liga_id": lg["id"], "liga": lg["name"], "temporada": lg["season"], "fixture_id": fx["id"],
                        "data": fx["date"][:10], "team_id": tm["team"]["id"], "time": tm["team"]["name"], "tecnico": tec,
                        "player_id": pid, "jogador": pl["player"]["name"], "funcao": f_, "formacao": form, "grid": grid,
                        "minutos": mins, "posse_time": posse.get(tm["team"]["id"]),
                        "gols": num(st["goals"]["total"]), "assistencias": num(st["goals"]["assists"]),
                        "finalizacoes": num(st["shots"]["total"]), "passes": num(st["passes"]["total"]),
                        "passes_certos": num(st["passes"]["accuracy"]), "passes_decisivos": num(st["passes"]["key"]),
                        "dribles_tentados": num(st["dribbles"]["attempts"]), "dribles_certos": num(st["dribbles"]["success"]),
                        "driblado": num(st["dribbles"]["past"]), "desarmes": num(st["tackles"]["total"]),
                        "interceptacoes": num(st["tackles"]["interceptions"]), "bloqueios": num(st["tackles"]["blocks"]),
                        "duelos": num(st["duels"]["total"]), "duelos_ganhos": num(st["duels"]["won"]),
                        "faltas_cometidas": num(st["fouls"]["committed"]), "faltas_sofridas": num(st["fouls"]["drawn"]),
                        "nota": num(st["games"]["rating"]) or None})
    return pd.DataFrame(linhas)


ATAQUE = ["gols", "assistencias", "finalizacoes", "passes_decisivos", "dribles_certos", "faltas_sofridas"]
POSSE = ["passes", "passes_certos"]
DEFESA = ["desarmes", "interceptacoes", "bloqueios", "duelos_ganhos"]
METRICAS = ATAQUE + POSSE + DEFESA + ["driblado", "faltas_cometidas"]


def por_temporada(j: pd.DataFrame, chave=("liga", "temporada", "player_id")) -> pd.DataFrame:
    j = j.copy()
    fator = 50 / (100 - j["posse_time"].fillna(50).clip(20, 80))
    for m in DEFESA:
        j[f"{m}_padj"] = j[m] * fator
    cols = METRICAS + [f"{m}_padj" for m in DEFESA]
    g = j.groupby(list(chave))
    t = g[cols + ["minutos"]].sum()
    t["jogos"] = g.size()
    t["posse_media"] = g["posse_time"].mean()
    t["funcao"] = g["funcao"].agg(lambda s: s.mode().iat[0])
    t["jogador"], t["time"] = g["jogador"].last(), g["time"].last()
    for m in cols:
        t[f"{m}_p90"] = t[m] / t["minutos"] * 90
    t["pct_passes_certos"] = 100 * t["passes_certos"] / t["passes"].where(t["passes"] > 0)
    t["pct_duelos"] = None
    return t.reset_index()


def main():
    j = ler()
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    j.to_parquet(SAIDA, index=False, compression="zstd", compression_level=19)
    print(f"{len(j):,} jogos de laterais/alas titulares | {j.fixture_id.nunique():,} partidas | ligas: {j.liga.nunique()}")
    return j


if __name__ == "__main__":
    main()
