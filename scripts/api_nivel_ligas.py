"""Nível de cada liga medido pelos jogadores que trocaram de liga (referência: Série A do Brasil).

Ideia: o mesmo jogador, na mesma função, em duas ligas em temporadas vizinhas. O quanto os números dele mudam
mede a diferença entre as ligas. Com centenas de trocas, uma regressão separa o efeito de cada liga:

    f(valor na liga B) - f(valor na liga A) = efeito(B) - efeito(A) + efeito de 1 ano a mais

f = log(valor por 90 + 0,05) nas contagens (efeito em %), f = valor nos percentuais e na nota (efeito em pontos).
Ridge (puxa para 0 = "igual à Série A" quem tem poucas trocas). Validação: 5 partes separadas por jogador,
prever o valor na liga nova com o ajuste x sem ajuste (supor que nada muda).

Saídas: referencias/nivel_ligas_fatores.csv, referencias/nivel_ligas_validacao.csv
Uso: python -X utf8 scripts/api_nivel_ligas.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

PASTA = Path(__file__).resolve().parent.parent
PERFIS = PASTA / "dados" / "tratados" / "api_perfis_temporada.parquet"
REF = PASTA / "referencias"
COPAS = {"CONMEBOL Libertadores", "CONMEBOL Sudamericana", "Copa Do Brasil"}
REFERENCIA = "Brazil | Serie A"
MIN_MIN = 600
ALFA = 3.0
CONTAGEM = ["gols_p90", "assistencias_p90", "chutes_p90", "passes_decisivos_p90", "passes_p90", "desarmes_padj",
            "interceptacoes_padj", "bloqueios_p90", "duelos_p90", "dribles_tentados_p90", "driblado_p90",
            "faltas_sofridas_p90", "faltas_cometidas_p90"]
PONTOS = ["passes_certos_pct", "duelos_ganhos_pct", "dribles_certos_pct", "nota"]
METRICAS = CONTAGEM + PONTOS
EPS = 0.05


def f(m, v):
    return np.log(v + EPS) if m in CONTAGEM else v


def f_inv(m, v):
    return np.exp(v) - EPS if m in CONTAGEM else v


def carregar():
    a = pd.read_parquet(PERFIS)
    a = a[~a.liga.isin(COPAS) & (a.minutos >= MIN_MIN) & a.funcao.notna() & (a.funcao != "Goleiro")].copy()
    a["lg"] = a.pais.astype(str) + " | " + a.liga.astype(str)
    return a


def pares(a):
    m = a.merge(a, on="player_id", suffixes=("_a", "_b"))
    m = m[(m.liga_id_a != m.liga_id_b) & (m.temporada_b - m.temporada_a).between(0, 1)]
    m = m[~((m.temporada_a == m.temporada_b) & (m.liga_id_a > m.liga_id_b))]      # mesmo ano: um sentido só
    return m[m.funcao_a.astype(str) == m.funcao_b.astype(str)].reset_index(drop=True)


def matriz(m, ligas):
    X = np.zeros((len(m), len(ligas) + 1))
    pos = {l: i for i, l in enumerate(ligas)}
    for k, (la, lb) in enumerate(zip(m.lg_a, m.lg_b)):
        if la in pos:
            X[k, pos[la]] -= 1
        if lb in pos:
            X[k, pos[lb]] += 1
    X[:, -1] = (m.temporada_b - m.temporada_a).to_numpy()                        # 1 ano a mais (idade, tempo)
    return X


def ajustar(m, metrica, ligas):
    from sklearn.linear_model import Ridge  # importado aqui: f/f_inv e as constantes funcionam sem sklearn
    y = f(metrica, m[f"{metrica}_b"].to_numpy()) - f(metrica, m[f"{metrica}_a"].to_numpy())
    ok = np.isfinite(y)
    r = Ridge(alpha=ALFA, fit_intercept=False).fit(matriz(m[ok], ligas), y[ok])
    return r, ok


def main() -> None:
    from sklearn.linear_model import Ridge
    from sklearn.model_selection import GroupKFold
    a = carregar()
    m = pares(a)
    todas = sorted(set(m.lg_a) | set(m.lg_b))
    ligas = [l for l in todas if l != REFERENCIA]
    n_pares = pd.concat([m.lg_a, m.lg_b]).value_counts()
    print(f"{len(m)} trocas de liga na mesma função ({m.player_id.nunique()} jogadores), {len(todas)} ligas")

    fatores, valid = [], []
    gkf = GroupKFold(n_splits=5)
    for met in METRICAS:
        r, ok = ajustar(m, met, ligas)
        ef = dict(zip(ligas, r.coef_[:-1]))
        ef[REFERENCIA] = 0.0
        for l in todas:
            fatores.append({"liga": l, "metrica": met, "efeito": ef[l], "trocas": int(n_pares.get(l, 0))})
        fatores.append({"liga": "(1 ano a mais)", "metrica": met, "efeito": r.coef_[-1], "trocas": int(ok.sum())})
        # validação: prever o valor na liga B
        mm = m[ok].reset_index(drop=True)
        ya, yb = f(met, mm[f"{met}_a"].to_numpy()), f(met, mm[f"{met}_b"].to_numpy())
        pred = np.empty(len(mm))
        for tr, te in gkf.split(mm, groups=mm.player_id):
            rr = Ridge(alpha=ALFA, fit_intercept=False).fit(matriz(mm.iloc[tr], ligas), (yb - ya)[tr])
            pred[te] = ya[te] + rr.predict(matriz(mm.iloc[te], ligas))
        erro_aj = np.mean(np.abs(f_inv(met, pred) - mm[f"{met}_b"]))
        erro_0 = np.mean(np.abs(mm[f"{met}_a"] - mm[f"{met}_b"]))
        valid.append({"metrica": met, "trocas": len(mm), "erro sem ajuste": erro_0, "erro com ajuste": erro_aj,
                      "% de erro a menos": 100 * (1 - erro_aj / erro_0)})

    fat = pd.DataFrame(fatores)
    fat["multiplicador"] = np.where(fat.metrica.isin(CONTAGEM), np.exp(fat.efeito), np.nan)
    fat.to_csv(REF / "nivel_ligas_fatores.csv", index=False, encoding="utf-8")
    v = pd.DataFrame(valid).round(3)
    v.to_csv(REF / "nivel_ligas_validacao.csv", index=False, encoding="utf-8")
    print(v.to_string(index=False))
    print(fat[fat.metrica == "nota"].sort_values("efeito").round(3).to_string(index=False))


if __name__ == "__main__":
    main()
