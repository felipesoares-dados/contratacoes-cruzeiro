"""Gêmeos com nível de liga ajustado para as posições que o Cruzeiro procura (janela de janeiro/2027).

Posições: lateral-direito, lateral-esquerdo e zagueiro (a imprensa só cita essas; meio e ataque só com venda).

1. Lado do lateral pela coluna do grid da escalação: coluna 1 = esquerda, última coluna = direita
   (conferido: Kaiki, Cuiabano e Alex Telles sempre na coluna 1; Fagner e Vitinho na última).
2. Valores "equivalente Série A" nas métricas que passaram na validação do Passo 11; percentil contra
   toda a Série A 2018-2026 na mesma função.
3. Referências do Artur Jorge: jogadores com 600+ min na função em Braga 2022 e 2023 (temporadas 22/23 e 23/24),
   Botafogo 2024 e Cruzeiro 2026. Al-Rayyan fica fora (Catar tem poucas trocas e nível incerto).
4. Perfil do Artur na posição = média dos percentis das referências, ponderada pelos minutos.
5. Candidatos: temporadas 2025 e 2026, 900+ min, até 28 anos, ligas da América do Sul e Portugal,
   fora do próprio Cruzeiro. Distância = raiz da média dos quadrados das diferenças de percentil.

Saída: relatorios/gemeos_cruzeiro.xlsx
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

PASTA = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PASTA / "scripts"))
import api_nivel_ligas as nl  # noqa: E402
import api_perfis as ap  # noqa: E402

REF = PASTA / "referencias"
SAIDA = PASTA / "relatorios" / "gemeos_cruzeiro.xlsx"

TIMES_ARTUR = [("SC Braga", 2022), ("SC Braga", 2023), ("Botafogo", 2024), ("Cruzeiro", 2026)]
PAISES = {"Brazil", "Argentina", "Chile", "Colombia", "Ecuador", "Paraguay", "Uruguay", "Portugal"}
IDADE_MAX = 28
ALVOS_IMPRENSA = {"Vitinho": "Botafogo", "Lorenzo": "Cuiaba"}

NOMES = {"gols_p90": "gols", "assistencias_p90": "assistências", "chutes_p90": "chutes",
         "passes_decisivos_p90": "passes decisivos", "passes_p90": "passes", "desarmes_padj": "desarmes (posse)",
         "interceptacoes_padj": "interceptações (posse)", "bloqueios_p90": "bloqueios", "duelos_p90": "duelos",
         "dribles_tentados_p90": "dribles tentados", "driblado_p90": "driblado", "faltas_sofridas_p90": "faltas sofridas",
         "faltas_cometidas_p90": "faltas cometidas", "passes_certos_pct": "% passe certo",
         "duelos_ganhos_pct": "% duelos ganhos", "dribles_certos_pct": "% drible certo", "nota": "nota"}


def lado_dos_laterais() -> pd.DataFrame:
    """% dos jogos como lateral pela esquerda, por jogador e temporada."""
    e = pd.read_parquet(ap.API / "escalacoes.parquet")
    t = e[e.titular & e.grid.notna() & e.player_id.notna()].copy()
    t[["r", "c"]] = t.grid.str.split(":", expand=True).astype(int)
    forma = t.groupby(["fixture_id", "team_id"]).r.apply(lambda r: [int((r == k).sum()) for k in range(1, r.max() + 1)])
    t = t.join(forma.rename("linhas"), on=["fixture_id", "team_id"])
    t["funcao"] = [ap.funcao(l, r, c) for l, r, c in zip(t.linhas, t.r, t.c)]
    t = t[t.funcao.isin(["Lateral/Ala", "Zagueiro"])].copy()
    n = t.linhas.map(lambda l: l[1])                       # jogadores na linha de defesa
    t["esquerda"] = np.where(t.funcao == "Lateral/Ala", (t.c == 1), (t.c < (n + 1) / 2)).astype(float)
    t.loc[(t.funcao == "Zagueiro") & (t.c == (n + 1) / 2), "esquerda"] = np.nan   # zagueiro central do trio
    t["player_id"] = t.player_id.astype("int64")
    temp = pd.read_parquet(ap.API / "partidas.parquet")[["fixture_id", "temporada"]]
    t = t.merge(temp, on="fixture_id")
    return (t.groupby(["player_id", "temporada", "funcao"]).esquerda.mean().rename("pct_esquerda").reset_index())


def carregar() -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    fat = pd.read_csv(REF / "nivel_ligas_fatores.csv")
    val = pd.read_csv(REF / "nivel_ligas_validacao.csv")
    ajusta = val[val["% de erro a menos"] >= 3].metrica.tolist()
    ef = fat.pivot_table(index="liga", columns="metrica", values="efeito")

    p = pd.read_parquet(PASTA / "dados" / "tratados" / "api_perfis_temporada.parquet")
    p = p[(p.minutos >= 600) & p.funcao.isin(["Lateral/Ala", "Zagueiro"]) & ~p.liga.isin(nl.COPAS)].copy()
    p["lg"] = p.pais.astype(str) + " | " + p.liga.astype(str)
    p = p[p.lg.isin(ef.index)]
    for mt in nl.METRICAS:
        e = p.lg.map(ef[mt]).fillna(0) if mt in ajusta else 0
        p[f"eq_{mt}"] = nl.f_inv(mt, nl.f(mt, p[mt].astype(float)) - e)

    p = p.merge(lado_dos_laterais(), on=["player_id", "temporada", "funcao"], how="left")
    p["posicao"] = np.where(p.funcao == "Zagueiro", "Zagueiro",
                            np.where(p.pct_esquerda >= 0.5, "Lateral-esquerdo", "Lateral-direito"))
    p.loc[(p.funcao == "Lateral/Ala") & p.pct_esquerda.isna(), "posicao"] = None
    p["lado_zagueiro"] = np.where(p.funcao != "Zagueiro", None,
                                  np.where(p.pct_esquerda >= 0.5, "esquerdo", np.where(p.pct_esquerda < 0.5, "direito", None)))
    p["nivel_nota"] = p.lg.map(ef["nota"]).round(2)

    pool = p[(p.lg == nl.REFERENCIA) & (p.minutos >= 900)]
    for mt in nl.METRICAS:
        p[f"pa_{mt}"] = 50.0
        for fun, g in p.groupby("funcao"):
            ref = np.sort(pool[pool.funcao == fun][f"eq_{mt}"].dropna().to_numpy())
            v = g[f"eq_{mt}"].fillna(np.nanmedian(ref)).to_numpy()
            p.loc[g.index, f"pa_{mt}"] = 100 * np.searchsorted(ref, v) / len(ref)
    return p, ef, ajusta


def main() -> None:
    p, ef, ajusta = carregar()
    PA = [f"pa_{mt}" for mt in nl.METRICAS]
    artur = pd.concat([p[(p.time == t) & (p.temporada == s)] for t, s in TIMES_ARTUR])
    artur = artur[artur.posicao.notna()]
    cand = p[p.temporada.isin([2025, 2026]) & (p.minutos >= 900) & p.pais.isin(PAISES)
             & (p.idade_hoje <= IDADE_MAX) & (p.time != "Cruzeiro") & p.posicao.notna()]

    abas, perfis, refs = {}, [], []
    for pos in ["Lateral-direito", "Lateral-esquerdo", "Zagueiro"]:
        r = artur[artur.posicao == pos]
        w = r.minutos.to_numpy(dtype=float)
        alvo = (r[PA].to_numpy() * w[:, None]).sum(0) / w.sum()
        perfis.append(pd.Series(np.round(alvo), index=[NOMES[m] for m in nl.METRICAS], name=pos))
        refs.append(r.assign(posicao_ref=pos)[["posicao_ref", "jogador", "time", "temporada", "minutos", "idade_hoje", "lado_zagueiro"]])

        # distância de cada referência ao perfil: mostra quanto o padrão do Artur é coerente
        c = cand[cand.posicao == pos].copy()
        c["distancia"] = np.sqrt(((c[PA].to_numpy() - alvo) ** 2).mean(axis=1))
        c = c.sort_values("distancia").drop_duplicates("player_id")
        c["parecido (%)"] = (100 - c.distancia).round(0)
        c["ranking"] = np.arange(1, len(c) + 1)
        c["nota equivalente Série A (percentil)"] = c["pa_nota"].round(0)
        c["mais ofensivo (perc.)"] = c[["pa_chutes_p90", "pa_passes_decisivos_p90", "pa_dribles_tentados_p90"]].mean(1).round(0)
        c["mais defensivo (perc.)"] = c[["pa_desarmes_padj", "pa_interceptacoes_padj", "pa_duelos_p90"]].mean(1).round(0)
        cols = ["ranking", "jogador", "time", "liga", "pais", "temporada", "idade_hoje", "minutos", "nivel_nota",
                "parecido (%)", "nota equivalente Série A (percentil)", "mais ofensivo (perc.)", "mais defensivo (perc.)"]
        tab = c[cols].rename(columns={"idade_hoje": "idade", "nivel_nota": "nível da liga (nota)"})
        tab["idade"] = tab.idade.round(1)
        abas[pos] = tab

    # o Artur tem um padrão na posição? referência (fora do perfil) x Série A, mesma distância
    padrao = []
    pool = p[(p.lg == nl.REFERENCIA) & (p.minutos >= 900) & p.posicao.notna()]
    for pos in ["Lateral-direito", "Lateral-esquerdo", "Zagueiro"]:
        r = artur[artur.posicao == pos].reset_index(drop=True)
        d_ref = []
        for i in range(len(r)):
            o = r.drop(i)
            w = o.minutos.to_numpy(dtype=float)
            a = (o[PA].to_numpy() * w[:, None]).sum(0) / w.sum()
            d_ref.append(np.sqrt(((r.loc[i, PA].to_numpy(dtype=float) - a) ** 2).mean()))
        w = r.minutos.to_numpy(dtype=float)
        a = (r[PA].to_numpy() * w[:, None]).sum(0) / w.sum()
        q = pool[(pool.posicao == pos) & ~pool.player_id.isin(r.player_id)]
        d_q = np.sqrt(((q[PA].to_numpy() - a) ** 2).mean(axis=1))
        padrao.append({"posição": pos, "referências": len(r),
                       "distância típica das referências (sem a própria)": round(float(np.median(d_ref)), 1),
                       "distância típica de um jogador da Série A": round(float(np.median(d_q)), 1),
                       "% da Série A mais perto que a referência típica": round(100 * float((d_q < np.median(d_ref)).mean())),
                       "leitura": ""})
    padrao = pd.DataFrame(padrao)
    padrao["leitura"] = np.select([padrao.iloc[:, 4] <= 15, padrao.iloc[:, 4] <= 40],
                                  ["padrão claro: ele escolhe o mesmo tipo", "padrão fraco"],
                                  "sem padrão: ele usa tipos diferentes (compare um a um)")

    # zagueiros: sem padrão claro, então gêmeos de cada zagueiro do Cruzeiro 2026
    um_a_um = []
    zc = cand[cand.posicao == "Zagueiro"]
    for _, r in artur[(artur.posicao == "Zagueiro") & (artur.time == "Cruzeiro")].iterrows():
        c = zc[zc.player_id != r.player_id].copy()
        c["distancia"] = np.sqrt(((c[PA].to_numpy() - r[PA].to_numpy(dtype=float)) ** 2).mean(axis=1))
        c = c.sort_values("distancia").drop_duplicates("player_id").head(8)
        um_a_um.append(pd.DataFrame({"gêmeo de": f"{r.jogador} ({r.lado_zagueiro or '?'})", "jogador": c.jogador, "time": c.time,
                                     "liga": c.liga, "temporada": c.temporada, "idade": c.idade_hoje.round(1),
                                     "lado": c.lado_zagueiro, "minutos": c.minutos,
                                     "nível da liga (nota)": c.nivel_nota, "parecido (%)": (100 - c.distancia).round(0),
                                     "nota equivalente Série A (percentil)": c.pa_nota.round(0)}))
    um_a_um = pd.concat(um_a_um)

    # alvos da imprensa: onde ficam no ranking
    linhas = []
    for nome, time in ALVOS_IMPRENSA.items():
        for pos, tab in abas.items():
            x = tab[(tab.jogador == nome) & (tab.time == time)]
            for _, l in x.iterrows():
                linhas.append({"alvo": nome, "posição": pos, "ranking": int(l.ranking), "de": len(tab),
                               "parecido (%)": l["parecido (%)"], "liga": l.liga, "temporada": l.temporada})
    imprensa = pd.DataFrame(linhas)

    leia = pd.DataFrame({"Leia primeiro": [
        "Gêmeos com nível de liga ajustado para as posições que a imprensa diz que o Cruzeiro procura (lateral-direito, lateral-esquerdo, zagueiro).",
        "Perfil do Artur = média (por minutos) dos percentis dos jogadores que ele usou na posição: Braga 22/23 e 23/24, Botafogo 2024, Cruzeiro 2026.",
        "Percentis contra toda a Série A 2018-2026 na mesma função, depois do desconto de nível da liga (Passo 11) nas métricas que passaram na validação: "
        + ", ".join(NOMES[m] for m in ajusta) + ".",
        "Candidatos: 2025 e 2026, 900+ min, até 28 anos, América do Sul e Portugal, fora do Cruzeiro. Cada jogador aparece uma vez (temporada mais parecida).",
        "'Parecido' mede estilo + nível juntos, não qualidade sozinha: confira a nota equivalente (percentil) ao lado.",
        "Lado do lateral pela coluna da escalação (coluna 1 = esquerda). Ala de 3 zagueiros conta como lateral.",
        "Fonte: API-Football (plano pago, uso de estudo). Não é recomendação de contratação: é a lista para o olho do analista.",
    ]})
    with pd.ExcelWriter(SAIDA) as xw:
        leia.to_excel(xw, sheet_name="Leia primeiro", index=False)
        pd.concat(perfis, axis=1).to_excel(xw, sheet_name="Perfil do Artur")
        pd.concat(refs).round(1).to_excel(xw, sheet_name="Referências", index=False)
        padrao.to_excel(xw, sheet_name="Padrão por posição", index=False)
        imprensa.to_excel(xw, sheet_name="Alvos da imprensa", index=False)
        um_a_um.to_excel(xw, sheet_name="Zagueiros um a um", index=False)
        for pos, tab in abas.items():
            tab.head(60).to_excel(xw, sheet_name=pos, index=False)

    print(pd.concat(perfis, axis=1).to_string())
    print(pd.concat(refs).round(1).to_string(index=False))
    for pos, tab in abas.items():
        print(f"\n== {pos} ({len(tab)} candidatos)")
        print(tab.head(12).to_string(index=False))
    print("\n", imprensa.to_string(index=False))
    print("\n", padrao.to_string(index=False))
    print("\n", um_a_um.to_string(index=False))


if __name__ == "__main__":
    main()
