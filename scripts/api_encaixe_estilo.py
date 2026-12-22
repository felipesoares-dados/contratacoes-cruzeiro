"""Encaixe de estilo de cada contratação com o clube de destino (complementa scripts/api_contratacoes_mercado.py).

Para cada contratação (com 12 meses ou "ainda cedo"):
- Perfil do contratado: estatísticas por 90 nos 365 dias ANTES da chegada (mínimo 450 minutos).
- Referência do clube: os titulares da MESMA função (grid, Passo 08) no clube de destino nos 180 dias antes da chegada
  (titular em 40%+ dos jogos), com o perfil por 90 deles NO clube nesse período (mínimo 450 minutos cada), média ponderada por minutos.
  É "o jeito que aquele clube usa a função" na chegada: só informação do passado.
- encaixe_estilo: correlação de Spearman entre os dois perfis (métricas padronizadas dentro da função). +1 = mesmo estilo; 0 = nada a ver.
- distancia_estilo: distância euclidiana média entre os perfis padronizados.
- nota_vs_titulares: nota do contratado antes da chegada (ajustada pela liga quando há fator) menos a nota dos titulares da função no clube.
  > 0 = chega com números melhores que os de quem já joga ali.
Goleiros ficam fora (as métricas de linha não descrevem goleiro).

Saída: dados/tratados/contratacoes_encaixe.parquet (chave: player_id, clube_id, chegada).
Uso: python -X utf8 scripts/api_encaixe_estilo.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from api_contratacoes_mercado import API, CORTE_TITULAR, carregar

PASTA = Path(__file__).resolve().parent.parent
SAIDA = PASTA / "dados" / "tratados" / "contratacoes_encaixe.parquet"
CONTAGEM = ["shots_total", "goals_total", "goals_assists", "passes_total", "passes_key", "tackles_total", "tackles_interceptions",
            "tackles_blocks", "duels_total", "dribbles_attempts", "dribbles_past", "fouls_drawn", "fouls_committed"]
MIN_MIN = 450
MEDIDAS = ["shots_total", "passes_total", "passes_key", "passes_accuracy", "tackles_total", "tackles_interceptions", "duels_total", "duels_won",
           "dribbles_attempts", "dribbles_success", "dribbles_past", "fouls_drawn", "fouls_committed"]     # numa partida inteira o total nunca é zero


def perfil(rows):
    """Perfil por 90 (contagens) + % de passe certo, % de duelo ganho e % de drible certo. None se < 450 minutos."""
    mins = rows.games_minutes.fillna(0).sum()
    if mins < MIN_MIN:
        return None, mins
    v, m = {}, rows.games_minutes.fillna(0)
    for c in CONTAGEM:                                      # vazio = jogo em que a API não mediu: sai da soma e dos minutos
        medidos = m[rows[c].notna()].sum() if c in MEDIDAS else mins
        v[c] = rows[c].fillna(0).sum() / medidos * 90 if medidos >= 0.5 * mins else np.nan
    q = rows[rows.passes_accuracy.notna()]
    pt, pa = q.passes_total.fillna(0).sum(), q.passes_accuracy.sum()
    v["passe_certo_pct"] = pa / pt if pt >= 50 else np.nan
    dt, dw = rows.duels_total.fillna(0).sum(), rows.duels_won.fillna(0).sum()
    v["duelo_ganho_pct"] = dw / dt if dt >= 30 else np.nan
    da, ds = rows.dribbles_attempts.fillna(0).sum(), rows.dribbles_success.fillna(0).sum()
    v["drible_certo_pct"] = ds / da if da >= 10 else np.nan
    return v, mins


def main():
    p, e, jt, ab, nomes, nasc = carregar()
    extra = pd.read_parquet(API / "jogadores_partida.parquet",
                            columns=["fixture_id", "player_id", "shots_total", "passes_total", "passes_accuracy", "tackles_total",
                                     "tackles_interceptions", "tackles_blocks", "duels_total", "duels_won", "dribbles_attempts",
                                     "dribbles_success", "dribbles_past", "fouls_drawn", "fouls_committed"]).drop_duplicates(["fixture_id", "player_id"])
    extra["passes_accuracy"] = pd.to_numeric(extra.passes_accuracy, errors="coerce")
    e = e.merge(extra, on=["fixture_id", "player_id"], how="left")
    e[MEDIDAS] = e[MEDIDAS].apply(pd.to_numeric, errors="coerce").fillna(0)
    e[MEDIDAS] = e[MEDIDAS].where(e.groupby("fixture_id")[MEDIDAS].transform("sum") > 0)      # ninguém com valor na partida = não medido
    jt_por_time = {t: g for t, g in jt.drop_duplicates(["fixture_id", "team_id"]).groupby("team_id")}
    por_jogador = {k: v for k, v in e.groupby("player_id", sort=False)}
    por_clube = {k: v for k, v in e.groupby("team_id", sort=False)}

    c = pd.read_parquet(PASTA / "dados" / "tratados" / "contratacoes_mercado.parquet")
    c = c[c.situacao.eq("contratação") & c.funcao.notna() & c.funcao.ne("Goleiro")]
    linhas = []
    for r in c.itertuples():
        g = por_jogador[r.player_id]
        antes = g[(g.data < r.chegada) & (g.data >= r.chegada - pd.Timedelta(days=365))]
        ps, mins_s = perfil(antes)
        cl = por_clube[r.clube_id]
        jan = cl[(cl.data < r.chegada) & (cl.data >= r.chegada - pd.Timedelta(days=180)) & (cl.player_id != r.player_id)]
        jtc = jt_por_time[r.clube_id]
        n_jan = jtc[(jtc.data < r.chegada) & (jtc.data >= r.chegada - pd.Timedelta(days=180))].fixture_id.nunique()
        refs, pesos, notas = [], [], []
        if n_jan >= 5:
            fj = jan.dropna(subset=["funcao"]).groupby("player_id").funcao.agg(lambda s: s.value_counts().index[0])
            tit = jan.groupby("player_id").titular.sum() / n_jan
            for pid in tit[(tit >= CORTE_TITULAR) & (tit.index.map(fj) == r.funcao)].index:
                rows = jan[jan.player_id == pid]
                pr, mr = perfil(rows)
                if pr is not None:
                    refs.append(pr); pesos.append(mr)
                    nr = rows.games_rating.dropna()
                    if len(nr):
                        notas.append((np.average(nr, weights=rows.loc[nr.index, "games_minutes"].fillna(0).clip(lower=1)), mr))
        x = {"player_id": r.player_id, "clube_id": r.clube_id, "chegada": r.chegada, "funcao": r.funcao,
             "referencias_no_clube": len(refs), "minutos_perfil_antes": mins_s}
        if ps is not None:
            x.update({f"s_{k}": v for k, v in ps.items()})
        if refs:
            ref = pd.DataFrame(refs).apply(lambda col: np.average(col.dropna(), weights=np.array(pesos)[col.notna().to_numpy()]) if col.notna().any() else np.nan)
            x.update({f"r_{k}": v for k, v in ref.items()})
        if notas:
            x["nota_titulares_clube"] = np.average([n for n, _ in notas], weights=[w for _, w in notas])
        linhas.append(x)
    d = pd.DataFrame(linhas)
    met = CONTAGEM + ["passe_certo_pct", "duelo_ganho_pct", "drible_certo_pct"]
    # padroniza dentro da função, com a média e o desvio dos perfis de ANTES dos contratados (não usa desfecho)
    for f, idx in d.groupby("funcao").groups.items():
        for k in met:
            mu, sd = d.loc[idx, f"s_{k}"].mean(), d.loc[idx, f"s_{k}"].std()
            for pre in ("s_", "r_"):
                if f"{pre}{k}" in d:
                    d.loc[idx, f"z{pre}{k}"] = (d.loc[idx, f"{pre}{k}"] - mu) / sd
    zs = d[[f"zs_{k}" for k in met]].to_numpy(); zr = d[[f"zr_{k}" for k in met]].to_numpy()
    enc, dist = [], []
    for a, b in zip(zs, zr):
        ok = ~np.isnan(a) & ~np.isnan(b)
        if ok.sum() >= 10:
            enc.append(spearmanr(a[ok], b[ok]).statistic); dist.append(np.sqrt(np.mean((a[ok] - b[ok]) ** 2)))
        else:
            enc.append(np.nan); dist.append(np.nan)
    d["encaixe_estilo"] = enc; d["distancia_estilo"] = dist
    base = c.set_index(["player_id", "clube_id", "chegada"])
    d = d.join(base[["nota_antes", "nota_ajustada_antes"]], on=["player_id", "clube_id", "chegada"])
    nota_s = d.nota_ajustada_antes.fillna(d.nota_antes)
    d["nota_vs_titulares"] = nota_s - d.nota_titulares_clube
    d = d.drop(columns=["nota_antes", "nota_ajustada_antes"])
    d.to_parquet(SAIDA, compression="zstd", compression_level=19, index=False)
    assert len(pd.read_parquet(SAIDA)) == len(d)
    print(f"{len(d):,} contratações de linha | com encaixe: {d.encaixe_estilo.notna().sum():,} | com nota x titulares: {d.nota_vs_titulares.notna().sum():,}".replace(",", "."))


if __name__ == "__main__":
    main()
