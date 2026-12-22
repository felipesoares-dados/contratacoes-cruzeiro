"""Tabelas do Power BI do Cruzeiro (gêmeos + relatório do jogador), a partir das mesmas funções dos Passos 12 e 13.

Jogadores escolhíveis: Série A e Série B do Brasil em 2026, com 900+ minutos (sem goleiros, como no Passo 12).
Gêmeos: os 30 mais parecidos (mesma posição; 2025-2026; 900+ min; as 17 métricas), para filtrar por país, idade e nível no Power BI.
Relatório: jogo a jogo de 2025-2026 em todas as competições da API.

Saída: powerbi/dados/*.csv (FORA do GitHub: dados da API-Football). Para o GitHub vão só os prints.
Uso (ambiente machine_learning):  E:\\Anaconda\\envs\\machine_learning\\python.exe -X utf8 scripts\\powerbi_dados.py [--so-gemeos | --so-comparar]
idx_alvo/idx_gemeo = linha do gemeos_base.parquet: o visual de Python do Power BI usa para desenhar o radar e as curvas.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

PASTA = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PASTA / "notebooks"))
from src import comparar as cp                     # noqa: E402
from src import gemeos as gm                       # noqa: E402
from src import relatorio_sem_eventos as rse       # noqa: E402

SAIDA = PASTA / "powerbi" / "dados"
N_GEMEOS = 30
ORDEM_FAIXA = {r: k for k, (_, _, r) in enumerate(rse.FAIXAS)}
ORDEM_ESTADO = {"perdendo": 0, "empatando": 1, "ganhando": 2}


def salvar(df: pd.DataFrame, nome: str):
    SAIDA.mkdir(parents=True, exist_ok=True)
    for c in df.select_dtypes("float").columns:                # float32 da API vira 32,2999...: arredonda
        df[c] = df[c].astype("float64").round(2)
    df.to_csv(SAIDA / f"{nome}.csv", sep=";", index=False, encoding="utf-8-sig", decimal=",")
    print(f"  {nome}.csv: {len(df):,} linhas")


def alvos(base: pd.DataFrame) -> pd.DataFrame:
    a = base[(base.pais == "Brazil") & base.liga.isin(["Serie A", "Serie B"]) & (base.temporada == 2026) & (base.minutos >= 900)]
    a = a.sort_values("minutos", ascending=False).drop_duplicates("player_id")
    a = a.assign(jogador=a.jogador.astype(str), time=a.time.astype(str), liga=a.liga.astype(str), posicao=a.posicao.astype(str))
    a = a.assign(Jogador=a.jogador + " (" + a.time + ")")
    dup = a.Jogador.duplicated(keep=False)
    a.loc[dup, "Jogador"] = a.Jogador + " #" + a.player_id.astype(str)
    return a


def tabelas_gemeos(base, a):
    pares, comp, pa = [], [], [f"pa_{m}" for m in gm.METRICAS]
    for k, (idx, alvo) in enumerate(a.iterrows()):
        t = gm.buscar_gemeos(base, idx, gm.METRICAS, n=N_GEMEOS)
        for r_idx, r in t.iterrows():
            par = f"{alvo.player_id}-{base.at[r_idx, 'player_id']}"
            pares.append({"Par": par, "player_id": alvo.player_id, "idx_alvo": idx, "idx_gemeo": r_idx, "Ranking": r.ranking, "Gêmeo": r.jogador, "Time": r.time,
                          "Liga": r.liga, "País": r["país"], "Temporada": r.temporada, "Posição": r["posição"], "Idade": r.idade,
                          "Minutos": r.minutos, "Parecido %": r["parecido (%)"], "Nota (percentil Série A)": r["nota (percentil Série A)"],
                          "Nível da liga ajustado": r["nível da liga ajustado"], "Maiores diferenças": r["maiores diferenças (gêmeo x jogador)"]})
            for o, m in enumerate(gm.METRICAS):
                comp.append({"Par": par, "Métrica": gm.NOMES[m], "OrdemMétrica": o,
                             "Escolhido": alvo[f"pa_{m}"], "Gêmeo": base.at[r_idx, f"pa_{m}"]})
        if k % 100 == 0:
            print(f"  gêmeos: {k}/{len(a)}")
    return pd.DataFrame(pares), pd.DataFrame(comp)


def tabelas_comparar():
    """Duas listas iguais e soltas (A e B) para a página 'Comparar dois jogadores': uma linha por jogador e temporada.
    O filtro de jogador mostra cada um uma vez; o de temporada é opcional (sem filtro = tudo somado)."""
    temps = cp.carregar_temporadas()
    jog = cp.jogadores(temps)
    rot = jog.jogador.astype(str) + " | " + jog.clubes
    rot = rot.where(~rot.str.lower().duplicated(keep=False), rot + " #" + jog.index.astype(str))
    c = temps[["player_id", "temporada"]].drop_duplicates().sort_values(["player_id", "temporada"])
    c["rotulo"] = c.player_id.map(rot)
    return {lado: c.rename(columns={"rotulo": f"Jogador {lado}", "player_id": f"id_{lado.lower()}", "temporada": f"Temporada {lado}"})[
        [f"Jogador {lado}", f"id_{lado.lower()}", f"Temporada {lado}"]] for lado in ("A", "B")}


def tabelas_relatorio(a):
    jogos, faixas, estados, parc = [], [], [], []
    ids = set(a.player_id)
    t0 = time.time()
    for k, pid in enumerate(a.player_id):
        try:
            d = rse.jogos_do_jogador(int(pid), temporadas=[2025, 2026])
        except Exception as e:                     # jogador sem jogo nos filtros
            print("  sem jogos:", pid, e)
            continue
        j, p = d["jogos"], d["participacoes"]
        if j.empty:
            continue
        jogos.append(pd.DataFrame({"player_id": pid, "Data": j.data.dt.date, "Competição": j.liga.astype(str) + " " + j.temporada.astype(str),
                                   "Time": j.time, "Adversário": j.adversario, "Mando": np.where(j.casa, "casa", "fora"),
                                   "Titular": np.where(j.reserva.fillna(False).astype(bool), "não", "sim"),
                                   "Minutos": j.minutos.round(0), "Nota": j.nota.round(2), "Gols": j.gols, "Assistências": j.assistencias}))
        fx = d["faixas"].groupby("faixa").minutos.sum()
        for r in rse.FAIXAS:
            nome = r[2]
            pp = p[p.faixa == nome]
            faixas.append({"player_id": pid, "Faixa": nome, "OrdemFaixa": ORDEM_FAIXA[nome], "Minutos em campo": round(fx.get(nome, 0.0)),
                           "Gols": int((pp.papel == "gol").sum()), "Assistências": int((pp.papel == "assistência").sum())})
        es = d["estado"].groupby("estado").minutos.sum()
        for nome in rse.ESTADOS:
            pp = p[p.estado == nome]
            estados.append({"player_id": pid, "Placar": nome, "OrdemPlacar": ORDEM_ESTADO[nome], "Minutos em campo": round(es.get(nome, 0.0)),
                            "Gols": int((pp.papel == "gol").sum()), "Assistências": int((pp.papel == "assistência").sum())})
        if len(p):
            nomes = rse.nomes_por_id(p.parceiro_id)
            q = p.dropna(subset=["parceiro_id"]).assign(Parceiro=lambda x: x.parceiro_id.map(nomes).fillna("?"),
                                                         Sentido=lambda x: np.where(x.papel == "gol", "passou para ele", "ele passou"))
            g = q.groupby(["Parceiro", "Sentido"]).size().rename("Gols").reset_index().assign(player_id=pid)
            parc.append(g)
        if k % 50 == 0:
            print(f"  relatório: {k}/{len(ids)} ({time.time() - t0:.0f}s)")
    return pd.concat(jogos), pd.DataFrame(faixas), pd.DataFrame(estados), pd.concat(parc)


def main():
    base = gm.carregar_base()
    a = alvos(base)
    print(f"jogadores escolhíveis: {len(a)} (Cruzeiro: {(a.time == 'Cruzeiro').sum()})")
    sel = a.assign(Liga=a.liga, Time=a.time, Posição=a.posicao, Idade=a.idade_hoje.round(1), Minutos=a.minutos.round(0),
                   **{"Nota (percentil Série A)": a.pa_nota.round(0)})[
        ["player_id", "Jogador", "Time", "Liga", "Posição", "Idade", "Minutos", "Nota (percentil Série A)"]]
    salvar(sel, "jogadores")
    for lado, t in tabelas_comparar().items():
        salvar(t, f"comparar_{lado.lower()}")
    if "--so-comparar" in sys.argv:
        return
    pares, comp = tabelas_gemeos(base, a)
    pares["Gêmeo (lista)"] = pares.Ranking.map("{:02d}. ".format) + pares["Gêmeo"] + " (" + pares.Time + ")"
    salvar(pares, "gemeos")
    salvar(comp, "comparacao")
    if "--so-gemeos" in sys.argv:
        return
    jogos, faixas, estados, parc = tabelas_relatorio(a)
    salvar(jogos, "jogos")
    salvar(faixas, "faixas")
    salvar(estados, "placar")
    salvar(parc, "parcerias")


if __name__ == "__main__":
    main()
