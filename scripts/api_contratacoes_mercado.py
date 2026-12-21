"""Contratações de TODOS os clubes da Série A e B (API-Football), com regra objetiva de sucesso.

Por que: 25 contratações do Cruzeiro (5 sucessos) não bastam para um modelo (Passo 05). Aqui a amostra vira o mercado.

Definições (todas só com jogos que estão na base da API; estaduais de jan-abr não estão):
- Jogo sênior = jogo finalizado (FT/AET/PEN) de competição profissional (ligas de base e sub-xx ficam fora).
- Contratação = primeira vez que o jogador aparece na relação (titular ou banco) de um clube C que disputa a Série A/B
  naquele ano, sendo que a aparição anterior dele na base foi por OUTRO clube.
    * "sem histórico": é a primeira aparição dele na base (veio da base do clube ou de liga que não coletamos) -> fica fora do modelo.
    * "histórico antigo": a aparição anterior foi há mais de 400 dias -> fica fora do modelo (lacuna de cobertura).
    * "retorno": já tinha jogado pelo próprio C antes (fim de empréstimo) -> fica fora do modelo.
- Sucesso (desfecho): nos 365 dias depois da chegada, foi TITULAR em pelo menos 40% dos jogos sêniores de C na base.
  Sair do clube antes conta como não-sucesso. Chegadas com menos de 365 dias de dados depois = "ainda cedo" (só recebem nota).
- Sinais (só ANTES da chegada, janela de 365 dias): % de titular no clube anterior, minutos, nota média, gols/assist./passes
  decisivos por 90, idade na chegada, posição, de onde veio (liga) e para onde foi (Série A ou B). Mais três (19/12/2026):
    * nível da liga de origem: quanto a nota infla naquela liga em relação à Série A (Passo 09, referencias/nivel_ligas_fatores.csv);
      nota_ajustada_antes = nota_antes - inflação da liga.
    * força do clube de destino: pontos por jogo na Série A/B da temporada ANTERIOR (e se estava na A ou na B).
    * concorrência na posição: quantos jogadores da mesma posição o clube tinha como titulares (40%+ dos jogos nos 180 dias
      antes da chegada) e que ainda estavam lá (relacionados nos 45 dias antes).
    * função fina pelo grid da escalação (7 funções do Passo 08: goleiro, zagueiro, lateral/ala, volante, meia, ponta, centroavante),
      tirada dos jogos ANTES da chegada; e a concorrência contada na mesma função.
    * lesões antes da chegada (tabela de lesões da API: só Série A desde 06/2024 e Europa desde 08/2025): jogos perdidos por lesão
      ou doença nos 365 dias antes, só no período coberto, por 180 dias cobertos; e se o jogador estava fora no último jogo antes de chegar.

Qualidade: lados de jogo com os times trocados pela API são detectados e corrigidos (corrigir_lados_trocados).
Saída: dados/tratados/contratacoes_mercado.parquet (zstd 19) e relatorios/contratacoes_mercado.csv (amostra legível).
Uso: python -X utf8 scripts/api_contratacoes_mercado.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

from api_perfis import funcoes_por_jogo          # função tática pelo grid (Passo 08)

PASTA = Path(__file__).resolve().parent.parent
API = PASTA / "dados" / "api_football"
SAIDA = PASTA / "dados" / "tratados" / "contratacoes_mercado.parquet"

BASE_IDS = {488, 540, 617, 618, 701, 702, 705, 740, 1041, 1086, 1107, 1114, 1128, 1179, 1183}   # competições de base
SERIE = {71: "Série A", 72: "Série B"}
JANELA_ANTES, JANELA_DEPOIS, LACUNA_MAX, CORTE_TITULAR = 365, 365, 400, 0.40


def origem(liga_id, pais):
    if liga_id == 71: return "Série A"
    if liga_id == 72: return "Série B"
    if liga_id in (73, 75, 629): return "Brasil: outras"
    if liga_id in (11, 13): return "Libertadores/Sul-Americana"
    if pais in ("Argentina", "Colombia", "Ecuador", "Paraguay", "Chile", "Uruguay", "Peru"): return "América do Sul"
    if pais in ("England", "Spain", "Italy", "Germany", "France"): return "Europa: top 5"
    if pais in ("Portugal", "Netherlands", "Belgium"): return "Europa: outras"
    return "Outros"


def corrigir_lados_trocados(e):
    """A API às vezes devolve as duas escalações de um jogo com os times trocados (ex.: Copa do Brasil 2025, oitavas).
    Se mais da metade dos jogadores de um lado tem como clube principal na temporada o ADVERSÁRIO, o lado é trocado."""
    dom = e.groupby(["player_id", "temporada"]).team_id.agg(lambda s: s.value_counts().index[0]).rename("dom")
    e = e.join(dom, on=["player_id", "temporada"])
    e["adversario"] = np.where(e.team_id.eq(e.mandante_id), e.visitante_id, e.mandante_id)
    lado = e.assign(do_adv=e.dom.eq(e.adversario)).groupby(["fixture_id", "team_id"]).do_adv.mean()
    trocar = lado[lado > 0.5].index
    m = e.set_index(["fixture_id", "team_id"]).index.isin(trocar)
    e.loc[m, "team_id"] = e.loc[m, "adversario"]
    print(f"lados de jogo com times trocados pela API e corrigidos: {len(trocar)} ({m.sum():,} linhas)".replace(",", "."), flush=True)
    return e.drop(columns=["dom", "adversario", "mandante_id", "visitante_id"])


def carregar():
    p = pd.read_parquet(API / "partidas.parquet")
    p = p[p.status.isin(["FT", "AET", "PEN"]) & ~p.liga_id.isin(BASE_IDS)].copy()
    p["data"] = pd.to_datetime(p.data, utc=True).dt.tz_localize(None)
    e = pd.read_parquet(API / "escalacoes.parquet", columns=["fixture_id", "team_id", "titular", "player_id", "player", "pos", "grid"])
    e = e.dropna(subset=["player_id"]).drop_duplicates(["fixture_id", "team_id", "player_id"])
    e["player_id"] = e.player_id.astype("int64")
    e = e.merge(p[["fixture_id", "data", "liga_id", "liga", "pais", "temporada", "mandante_id", "visitante_id"]], on="fixture_id")  # só sêniores finalizados
    e = corrigir_lados_trocados(e)
    f = funcoes_por_jogo(e)                                                 # depois da correção dos lados
    e = e.merge(f[["fixture_id", "player_id", "funcao"]], on=["fixture_id", "player_id"], how="left").drop(columns="grid")
    jp = pd.read_parquet(API / "jogadores_partida.parquet",
                         columns=["fixture_id", "player_id", "games_minutes", "games_rating", "goals_total",
                                  "goals_assists", "passes_key"]).drop_duplicates(["fixture_id", "player_id"])
    jp["games_rating"] = pd.to_numeric(jp.games_rating, errors="coerce")
    e = e.merge(jp, on=["fixture_id", "player_id"], how="left")          # sem team_id: a API às vezes troca os lados
    # jogos de cada clube (para o denominador do % de titular)
    jt = pd.concat([p[["fixture_id", "data", "mandante_id"]].rename(columns={"mandante_id": "team_id"}),
                    p[["fixture_id", "data", "visitante_id"]].rename(columns={"visitante_id": "team_id"})])
    # clubes que disputam Série A/B em cada ano
    ab = pd.concat([p[p.liga_id.isin(SERIE)][["temporada", "liga_id", "mandante_id"]].rename(columns={"mandante_id": "team_id"}),
                    p[p.liga_id.isin(SERIE)][["temporada", "liga_id", "visitante_id"]].rename(columns={"visitante_id": "team_id"})]).drop_duplicates()
    nomes = pd.concat([p[["mandante_id", "mandante"]].set_axis(["team_id", "clube"], axis=1),
                       p[["visitante_id", "visitante"]].set_axis(["team_id", "clube"], axis=1)]).drop_duplicates("team_id").set_index("team_id").clube
    nasc = pd.read_parquet(API / "jogadores_temporada.parquet", columns=["id", "nascimento"]).dropna().drop_duplicates("id").set_index("id").nascimento
    return p, e, jt, ab, nomes, pd.to_datetime(nasc, errors="coerce")


def forca_dos_clubes(p):
    """Pontos por jogo de cada clube na Série A/B, por temporada (para a força do clube na temporada ANTERIOR à chegada)."""
    q = p[p.liga_id.isin(SERIE)].dropna(subset=["gols_m", "gols_v"])
    pts_m = np.select([q.gols_m > q.gols_v, q.gols_m == q.gols_v], [3, 1], 0)
    pts_v = np.select([q.gols_v > q.gols_m, q.gols_m == q.gols_v], [3, 1], 0)
    t = pd.concat([pd.DataFrame({"temporada": q.temporada, "liga_id": q.liga_id, "team_id": q.mandante_id, "pts": pts_m}),
                   pd.DataFrame({"temporada": q.temporada, "liga_id": q.liga_id, "team_id": q.visitante_id, "pts": pts_v})])
    return t.groupby(["temporada", "team_id"]).agg(ppg=("pts", "mean"), liga_id=("liga_id", "first"))


NAO_LESAO = {"Yellow Cards", "Red Card", "Suspended", "Suspension", "Inactive", "International duty", "Coach's decision",
             "Loan agreement", "Rest", "Personal Reasons", "Lacking Match Fitness", "Contract dispute", "Not registered"}


def carregar_lesoes():
    l = pd.read_parquet(API / "lesoes.parquet")
    l["data"] = pd.to_datetime(l.data, utc=True).dt.tz_localize(None)
    inicio = l.groupby("liga_id").data.min()                                 # começo da cobertura de cada liga
    l = l[l.tipo.eq("Missing Fixture") & ~l.motivo.isin(NAO_LESAO)].drop_duplicates(["player_id", "fixture_id"])
    return {k: v.data.sort_values().to_numpy() for k, v in l.groupby("player_id")}, inicio


def jogos_do_clube(jt, team, ini, fim):
    d = jt[(jt.team_id == team) & (jt.data >= ini) & (jt.data < fim)]
    return d.fixture_id.nunique()


def main():
    p, e, jt, ab, nomes, nasc = carregar()
    ultimo_dia = p.data.max()
    ab_set = set(zip(ab.temporada, ab.team_id))
    divisao = ab.sort_values("liga_id").drop_duplicates(["temporada", "team_id"]).set_index(["temporada", "team_id"]).liga_id
    jt_por_time = {t: g.sort_values("data") for t, g in jt.drop_duplicates(["fixture_id", "team_id"]).groupby("team_id")}
    forca = forca_dos_clubes(p)
    f = pd.read_csv(PASTA / "referencias" / "nivel_ligas_fatores.csv")
    inflacao = f[f.metrica.eq("nota") & f.liga.str.contains(r" \| ")].set_index("liga").efeito
    pos_jogador = e.dropna(subset=["pos"]).groupby("player_id").pos.agg(lambda s: s.value_counts().index[0])
    e["pos_j"] = e.player_id.map(pos_jogador)
    por_clube = {t: g for t, g in e.groupby("team_id", sort=False)}
    lesoes, inicio_lesoes = carregar_lesoes()

    e = e.sort_values(["player_id", "data"])
    linhas = []
    for pid, g in e.groupby("player_id", sort=False):
        times = g.team_id.to_numpy(); datas = g.data.to_numpy(); temps = g.temporada.to_numpy()
        ja_jogou = set()
        for i in range(len(g)):
            t = times[i]
            novo_clube = i == 0 or times[i - 1] != t
            if novo_clube and (temps[i], t) in ab_set:
                chegada = pd.Timestamp(datas[i])
                if i == 0:
                    situ = "sem histórico"
                elif t in ja_jogou:
                    situ = "retorno"
                elif (chegada - pd.Timestamp(datas[i - 1])).days > LACUNA_MAX:
                    situ = "histórico antigo"
                else:
                    situ = "contratação"
                linhas.append((pid, t, chegada, int(temps[i]), situ, times[i - 1] if i else np.nan))
            ja_jogou.add(t)
    c = pd.DataFrame(linhas, columns=["player_id", "team_id", "chegada", "temporada", "situacao", "clube_anterior_id"])
    c = c.drop_duplicates(["player_id", "team_id", "situacao", "temporada"])
    print("eventos de chegada:", c.situacao.value_counts().to_dict(), flush=True)

    por_jogador = {k: v for k, v in e.groupby("player_id", sort=False)}
    reg = []
    for r in c.itertuples():
        g = por_jogador[r.player_id]
        antes = g[(g.data < r.chegada) & (g.data >= r.chegada - pd.Timedelta(days=JANELA_ANTES))]
        depois = g[(g.data >= r.chegada) & (g.data < r.chegada + pd.Timedelta(days=JANELA_DEPOIS)) & (g.team_id == r.team_id)]
        jt_c = jt_por_time[r.team_id]
        n_depois = jt_c[(jt_c.data >= r.chegada) & (jt_c.data < r.chegada + pd.Timedelta(days=JANELA_DEPOIS))].fixture_id.nunique()
        x = {"player_id": r.player_id, "jogador": g.player.iloc[-1], "clube_id": r.team_id, "clube": nomes.get(r.team_id),
             "divisao_destino": SERIE.get(divisao.get((r.temporada, r.team_id))), "chegada": r.chegada, "temporada": r.temporada,
             "situacao": r.situacao, "clube_anterior": nomes.get(r.clube_anterior_id),
             "posicao": g.pos.dropna().mode().iloc[0] if g.pos.notna().any() else None,
             "idade_chegada": (r.chegada - nasc.get(r.player_id)).days / 365.25 if pd.notna(nasc.get(r.player_id)) else np.nan,
             "jogos_clube_depois": n_depois, "titular_depois": int(depois.titular.sum()), "relacionado_depois": len(depois)}
        x["pct_titular_depois"] = x["titular_depois"] / n_depois if n_depois else np.nan
        x["janela_completa"] = r.chegada + pd.Timedelta(days=JANELA_DEPOIS) <= ultimo_dia
        if len(antes):
            ant = antes[antes.team_id == antes.team_id.iloc[-1]]           # último clube antes da chegada
            jt_a = jt_por_time.get(ant.team_id.iloc[0])
            n_ant = jt_a[(jt_a.data >= ant.data.min()) & (jt_a.data < r.chegada)].fixture_id.nunique() if jt_a is not None else 0
            mins = antes.games_minutes.fillna(0)
            m = mins.sum()
            x.update({"liga_origem": origem(ant.liga_id.mode().iloc[0], ant.pais.mode().iloc[0]),
                      "jogos_antes": len(antes), "titular_antes": int(antes.titular.sum()),
                      "pct_titular_antes": ant.titular.sum() / n_ant if n_ant else np.nan,
                      "minutos_antes": m if antes.games_minutes.notna().any() else np.nan,
                      "nota_antes": np.average(antes.games_rating.dropna(), weights=mins[antes.games_rating.notna()].clip(lower=1)) if antes.games_rating.notna().any() else np.nan,
                      "gols_p90_antes": antes.goals_total.fillna(0).sum() / m * 90 if m >= 270 else np.nan,
                      "assist_p90_antes": antes.goals_assists.fillna(0).sum() / m * 90 if m >= 270 else np.nan,
                      "passes_decisivos_p90_antes": antes.passes_key.fillna(0).sum() / m * 90 if m >= 270 else np.nan})
        # força do clube de destino na temporada anterior (só informação já fechada na chegada)
        fa = forca.loc[(r.temporada - 1, r.team_id)] if (r.temporada - 1, r.team_id) in forca.index else None
        x["ppg_destino_ant"] = fa.ppg if fa is not None else np.nan
        x["destino_na_A_ant"] = (float(fa.liga_id == 71)) if fa is not None else np.nan
        # concorrência: titulares da mesma posição que o clube já tinha e que seguiam lá
        cl = por_clube[r.team_id]
        pos = pos_jogador.get(r.player_id)
        jan = cl[(cl.data < r.chegada) & (cl.data >= r.chegada - pd.Timedelta(days=180)) & (cl.player_id != r.player_id)]
        n_jan = jt_c[(jt_c.data < r.chegada) & (jt_c.data >= r.chegada - pd.Timedelta(days=180))].fixture_id.nunique()
        # função fina do contratado: a mais frequente nos jogos ANTES da chegada (se não houver, a da carreira toda)
        fa_ = antes.funcao.dropna() if len(antes) else pd.Series(dtype=str)
        x["funcao"] = fa_.value_counts().index[0] if len(fa_) else (g.funcao.dropna().value_counts().index[0] if g.funcao.notna().any() else None)
        x["funcao_de_antes"] = bool(len(fa_))
        if pos is not None and n_jan >= 5:
            tit = jan[jan.pos_j.eq(pos)].groupby("player_id").titular.sum() / n_jan
            ainda = set(jan[jan.data >= r.chegada - pd.Timedelta(days=45)].player_id)
            x["concorrentes_titulares"] = int(((tit >= CORTE_TITULAR) & tit.index.isin(ainda)).sum())
            if x["funcao"] is not None:
                fj = jan.dropna(subset=["funcao"]).groupby("player_id").funcao.agg(lambda s_: s_.value_counts().index[0])
                titf = jan.groupby("player_id").titular.sum() / n_jan
                ok = (titf >= CORTE_TITULAR) & titf.index.isin(ainda) & (titf.index.map(fj) == x["funcao"])
                x["concorrentes_funcao"] = int(ok.sum())
            else:
                x["concorrentes_funcao"] = np.nan
        else:
            x["concorrentes_titulares"] = np.nan; x["concorrentes_funcao"] = np.nan
        # nível da liga de origem (liga nacional mais jogada na janela; copas e continentais não têm fator)
        if len(antes):
            nac = antes[~antes.liga_id.isin([11, 13, 73])]
            nome = (nac if len(nac) else antes).pipe(lambda t: (t.pais + " | " + t.liga).mode().iloc[0])
            x["liga_origem_nome"] = nome
            x["inflacao_nota_origem"] = inflacao.get(nome, np.nan)
            x["nota_ajustada_antes"] = x["nota_antes"] - x["inflacao_nota_origem"] if pd.notna(x.get("nota_antes")) else np.nan
        # lesões antes da chegada, só no período em que a liga do clube anterior tem a tabela de lesões
        cob = [inicio_lesoes[l_] for l_ in (antes.liga_id.unique() if len(antes) else []) if l_ in inicio_lesoes.index]
        if cob:
            ini = max(r.chegada - pd.Timedelta(days=JANELA_ANTES), min(cob))
            dias = (r.chegada - ini).days
            datas_l = lesoes.get(r.player_id, np.array([], dtype="datetime64[ns]"))
            n_l = int(((datas_l >= np.datetime64(ini)) & (datas_l < np.datetime64(r.chegada))).sum())
            x["lesao_dias_cobertos"] = dias
            x["lesao_jogos_perdidos_antes"] = n_l
            x["lesao_por_180d"] = n_l / dias * 180 if dias >= 120 else np.nan
            ult = antes.data.max()
            x["chegou_lesionado"] = float(((datas_l > np.datetime64(ult)) & (datas_l < np.datetime64(r.chegada))).any())
        reg.append(x)
    d = pd.DataFrame(reg)
    d["sucesso"] = np.where(d.janela_completa, (d.pct_titular_depois >= CORTE_TITULAR).astype(float), np.nan)
    d["degrau"] = d.liga_origem.map({"Série B": "B", "Série A": "A"}).fillna("outra") + "→" + d.divisao_destino.str[-1]
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    d.to_parquet(SAIDA, compression="zstd", compression_level=19, index=False)
    volta = pd.read_parquet(SAIDA); assert len(volta) == len(d)
    d.to_csv(PASTA / "relatorios" / "contratacoes_mercado.csv", sep=";", decimal=",", index=False, encoding="utf-8-sig")
    m = d[(d.situacao == "contratação") & d.janela_completa]
    print(f"{len(d):,} chegadas | contratações com janela completa: {len(m):,} | sucesso: {m.sucesso.mean():.1%}".replace(",", "."))
    return d


if __name__ == "__main__":
    main()
