"""Base do comparador (Passo 14 e página 3 do Power BI): todas as temporadas de liga de cada jogador de linha, para somar por jogador.

Diferença para a gemeos_base: não corta as temporadas com menos de 450 minutos (o corte vale para a soma do jogador).
O desconto do nível da liga é o mesmo do Passo 12, aplicado temporada por temporada, antes de somar. Copas ficam de fora
(não há fator de nível para elas). A soma em si é feita em notebooks/src/comparar.py (função `juntar`).

Lacunas da API: na Série A não há passes certos antes de setembro/2020 nem duelos de agosto a dezembro/2019 (vêm vazios e virariam
zero). Regra: se numa partida ninguém tem valor numa métrica de volume, a partida fica sem dado nela; cada métrica usa só os minutos
em que foi medida (colunas w_*: minutos medidos ou, nos percentuais, tentativas medidas).

Saída: dados/tratados/jogador_temporadas.parquet
Uso: python -X utf8 scripts/montar_base_jogadores.py   (depois de scripts/montar_base_gemeos.py)
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

PASTA = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PASTA / "scripts"))
import api_nivel_ligas as nl  # noqa: E402
from api_medidas import PCT, VOLUME, medidas  # noqa: E402

REF, TRAT = PASTA / "referencias", PASTA / "dados" / "tratados"
SAIDA = TRAT / "jogador_temporadas.parquet"
MIN_TOTAL = 450


API = PASTA / "dados" / "api_football"
MIN_MEDIDO = 450          # campanha de referência precisa de 450+ minutos medidos na métrica


def main():
    fat, val = pd.read_csv(REF / "nivel_ligas_fatores.csv"), pd.read_csv(REF / "nivel_ligas_validacao.csv")
    ajusta = val[val["% de erro a menos"] >= 3].metrica.tolist()
    ef = fat.pivot_table(index="liga", columns="metrica", values="efeito")
    p = pd.read_parquet(TRAT / "api_perfis_temporada.parquet")
    p = p[~p.liga.isin(nl.COPAS)].copy()
    fun = p.dropna(subset=["funcao"]).groupby(["player_id", "funcao"]).minutos.sum().reset_index().sort_values("minutos").drop_duplicates("player_id", keep="last")
    p = p[p.player_id.isin(fun[fun.funcao != "Goleiro"].player_id) & (p.funcao != "Goleiro")]
    p = p[p.groupby("player_id").minutos.transform("sum") >= MIN_TOTAL]
    lg = p.pais.astype(str) + " | " + p.liga.astype(str)
    p["nivel_ajustado"] = lg.isin(ef.index)
    n, antes = len(p), p.copy()
    p = p.drop(columns=list(VOLUME) + list(PCT)).merge(medidas(API), on=["player_id", "liga_id", "temporada"], how="left", validate="one_to_one").set_index(p.index)
    assert len(p) == n
    fator = 50 / (100 - p.posse_media.astype(float).fillna(50))              # mesma correção pela posse do api_perfis.py
    for m in ("desarmes_padj", "interceptacoes_padj"):
        p[m] = p[m] * fator
    for m in nl.METRICAS:
        if m not in VOLUME and m not in PCT and m != "nota":
            p[f"w_{m}"] = p.minutos
    dif = {m: round(100 * float((~np.isclose(p[m].astype(float), antes[m].astype(float), rtol=2e-3, atol=1e-2, equal_nan=True)).mean()), 1) for m in nl.METRICAS}
    print("% das temporadas que mudaram com a correção das lacunas:", dif)
    for m in nl.METRICAS:
        e = lg.map(ef[m]).fillna(0) if m in ajusta else 0
        p[f"eq_{m}"] = nl.f_inv(m, nl.f(m, p[m].astype(float)) - e)
    chave = ["player_id", "time", "liga", "pais", "temporada"]
    g = pd.read_parquet(TRAT / "gemeos_base.parquet", columns=chave + ["posicao", "pool_serie_a", "eq_desarmes_padj"])
    for c in ("time", "liga", "pais", "jogador", "funcao", "nacionalidade"):
        p[c] = p[c].astype("object")
        if c in g:
            g[c] = g[c].astype("object")
    p = p.merge(g.rename(columns={"eq_desarmes_padj": "conf"}), on=chave, how="left", validate="one_to_one")
    v = p.conf.notna() & np.isclose(p.w_desarmes_padj, p.minutos)           # onde não havia lacuna, tem de dar o mesmo número (a posse vem arredondada)
    assert len(p) == n and v.mean() > 0.5 and np.allclose(p.eq_desarmes_padj[v], p.conf[v], rtol=5e-3, atol=5e-3), "não bate com a gemeos_base"
    p["posicao"] = p.posicao.astype("object").fillna(p.funcao)
    p["pool_serie_a"] = p.pool_serie_a.fillna(False).astype(bool)
    cols = ["player_id", "jogador", "time", "liga", "pais", "temporada", "funcao", "posicao", "minutos", "jogos", "titular_em", "idade_hoje", "nacionalidade",
            "altura_cm", "nivel_ajustado", "pool_serie_a"]
    p["fora_ref"] = ""                                                       # métricas mal medidas: a campanha não serve de referência nelas
    for m in nl.METRICAS:
        med = p[f"min_{m}"] if m in PCT else p[f"w_{m}"]
        p.loc[p.pool_serie_a & (med < MIN_MEDIDO), "fora_ref"] += m + " "
    p = p[cols + ["fora_ref"] + nl.METRICAS + [f"eq_{m}" for m in nl.METRICAS] + [f"w_{m}" for m in nl.METRICAS]].sort_values(["pool_serie_a", "player_id", "temporada"], ignore_index=True)
    p.to_parquet(SAIDA, compression="zstd", compression_level=19, index=False)
    assert len(pd.read_parquet(SAIDA)) == len(p)
    print(f"{len(p):,} temporadas de {p.player_id.nunique():,} jogadores; referência Série A: {p.pool_serie_a.sum()} (gemeos_base: {g.pool_serie_a.sum()})")


if __name__ == "__main__":
    main()
