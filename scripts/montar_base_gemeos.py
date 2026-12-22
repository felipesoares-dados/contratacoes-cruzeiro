"""Base da ferramenta de gêmeos (Passo 12): todos os jogadores de linha, uma linha por jogador-temporada-liga.

Para cada jogador-temporada (450+ minutos, sem copas, sem goleiros):
- métricas por 90 (as 17 do Passo 09: contagens por 90 ou ajustadas pela posse, % de acerto e nota);
- valor "equivalente Série A": desconto do nível da liga (fatores do Passo 09) nas métricas que passaram na validação.
  Liga sem fator: fica o valor bruto e a coluna `nivel_ajustado` = False (a ferramenta avisa);
- percentil (0 a 100) do valor equivalente contra a Série A 2018-2026 (900+ minutos) na mesma função pelo grid;
- posição: zagueiro, lateral-direito/esquerdo (pela coluna do grid), volante, meia, ponta, centroavante.

A base serve para BUSCAR jogadores com características parecidas para o scout avaliar. Não prevê desempenho.

Saída: dados/tratados/gemeos_base.parquet
Uso: python -X utf8 scripts/montar_base_gemeos.py
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

PASTA = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PASTA / "scripts"))
import api_nivel_ligas as nl  # noqa: E402
from api_gemeos_cruzeiro import lado_dos_laterais  # noqa: E402

REF = PASTA / "referencias"
SAIDA = PASTA / "dados" / "tratados" / "gemeos_base.parquet"
MIN_BASE = 450
MIN_POOL = 900


def main(entrada: Path | None = None, saida: Path | None = None) -> None:
    """entrada/saida trocáveis: um estudo à parte pode usar outros perfis sem mexer na base do Passo 12."""
    entrada = entrada or PASTA / "dados" / "tratados" / "api_perfis_temporada.parquet"
    saida = saida or SAIDA
    fat = pd.read_csv(REF / "nivel_ligas_fatores.csv")
    val = pd.read_csv(REF / "nivel_ligas_validacao.csv")
    ajusta = val[val["% de erro a menos"] >= 3].metrica.tolist()
    ef = fat.pivot_table(index="liga", columns="metrica", values="efeito")

    p = pd.read_parquet(entrada)
    p = p[(p.minutos >= MIN_BASE) & p.funcao.notna() & p.funcao.ne("Goleiro") & ~p.liga.isin(nl.COPAS)].copy()
    p["lg"] = p.pais.astype(str) + " | " + p.liga.astype(str)
    p["nivel_ajustado"] = p.lg.isin(ef.index)
    for mt in nl.METRICAS:
        e = p.lg.map(ef[mt]).fillna(0) if mt in ajusta else 0
        p[f"eq_{mt}"] = nl.f_inv(mt, nl.f(mt, p[mt].astype(float)) - e)

    lado = lado_dos_laterais()
    p = p.merge(lado, on=["player_id", "temporada", "funcao"], how="left")
    p["posicao"] = p.funcao
    lat = p.funcao.eq("Lateral/Ala")
    p.loc[lat, "posicao"] = np.where(p.loc[lat, "pct_esquerda"] >= 0.5, "Lateral-esquerdo",
                                     np.where(p.loc[lat, "pct_esquerda"] < 0.5, "Lateral-direito", "Lateral (lado ?)"))
    p["nivel_liga_nota"] = p.lg.map(ef["nota"]).round(2)

    pool = p[(p.lg == nl.REFERENCIA) & (p.minutos >= MIN_POOL)]
    for mt in nl.METRICAS:
        p[f"pa_{mt}"] = np.nan
        for fun, g in p.groupby("funcao"):
            ref = np.sort(pool.loc[pool.funcao == fun, f"eq_{mt}"].dropna().to_numpy())
            v = g[f"eq_{mt}"].to_numpy(dtype=float)
            pa = 100 * np.searchsorted(ref, v, side="right") / len(ref)
            p.loc[g.index, f"pa_{mt}"] = np.where(np.isnan(v), np.nan, pa)
    p["pool_serie_a"] = (p.lg == nl.REFERENCIA) & (p.minutos >= MIN_POOL)

    cols = (["player_id", "jogador", "time", "liga", "pais", "temporada", "funcao", "posicao", "pct_esquerda", "minutos", "jogos",
             "titular_em", "idade_hoje", "nascimento", "nacionalidade", "altura_cm", "nivel_ajustado", "nivel_liga_nota", "pool_serie_a"]
            + nl.METRICAS + [f"eq_{m}" for m in nl.METRICAS] + [f"pa_{m}" for m in nl.METRICAS])
    b = p[cols].reset_index(drop=True)
    b.to_parquet(saida, compression="zstd", compression_level=19, index=False)
    assert len(pd.read_parquet(saida)) == len(b)
    print(f"{len(b):,} jogador-temporadas | {b.player_id.nunique():,} jogadores | nível ajustado: {b.nivel_ajustado.mean():.0%}".replace(",", "."))
    print(b.posicao.value_counts().to_string())
    print("pool Série A por função:", b[b.pool_serie_a].funcao.value_counts().to_dict())


if __name__ == "__main__":
    main()
