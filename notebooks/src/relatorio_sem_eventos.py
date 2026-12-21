"""Relatório do jogador SEM dados de evento (API-Football): o que os totais por jogo, a escalação e a súmula permitem mostrar
sem inventar coordenada.

Painéis:
  1. Onde é escalado  : a casa do jogador na formação (grid linha:coluna da escalação), % dos jogos como titular.
                        É a posição no desenho tático, NÃO o lugar onde ele circula (isso exige dado de evento).
  2. Gols e assistências por faixa de minuto (súmula: minuto de cada gol e quem deu o passe).
  3. Por placar       : minutos jogados perdendo, empatando e ganhando, e gols + assistências por 90 em cada situação.
  4. Parcerias        : quem dá o passe para ele marcar e para quem ele dá (rede de assistências, sempre rala).
  5. Jogo a jogo      : nota de cada jogo (tamanho = minutos) e média móvel de 5 jogos; gols marcados em verde.
  6. Resumo           : jogos, titularidade, minutos, gols, assistências, por 90, nota.

Na base (Copinha 2024-2026, sub-20, sub-17) a API só traz os gols com minuto, sem escalação nem assistência:
o relatório mostra só os painéis de gol (contagens, sem "por 90", porque os minutos não existem).

Regras da súmula (conferidas: o placar refeito pelos gols bate com o placar final em 99,8% dos jogos encerrados):
  * gol contra: o time do evento é o time que se beneficiou;
  * disputa de pênaltis: gols no minuto 120 ou depois em jogos decididos nos pênaltis saem (não são do jogo);
  * minutos em campo: titular entra no 0; reserva entra no minuto da substituição (na API, assist_id = quem entra);
    sai no minuto em que é substituído (player_id = quem sai) ou no vermelho; senão, no fim do jogo.
"""
from __future__ import annotations

import unicodedata
from functools import lru_cache

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyarrow.dataset as ds
from mplsoccer import VerticalPitch

from .config import D, R

API = D / "api_football"
SAIDA = R / "relatorios_sem_eventos"
AZUL, LARANJA, CINZA, VERDE, VERMELHO = "#1a73e8", "#e8710a", "#9aa0a6", "#188038", "#d93025"
TEXTO, LINHA = "#3c4043", "#5f6368"
FAIXAS = [(0, 15, "0-15"), (16, 30, "16-30"), (31, 45, "31-45+"), (46, 60, "46-60"), (61, 75, "61-75"), (76, 200, "76-90+")]
ESTADOS = ["perdendo", "empatando", "ganhando"]
COR_ESTADO = {"perdendo": VERMELHO, "empatando": CINZA, "ganhando": VERDE}


def _sem_acento(t: str) -> str:
    return unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()


# ----------------------------------------------------------------------------------------------- dados
@lru_cache(maxsize=1)
def partidas() -> pd.DataFrame:
    p = pd.read_parquet(API / "partidas.parquet")
    p["data"] = pd.to_datetime(p.data, utc=True, errors="coerce").dt.tz_localize(None)
    return p


@lru_cache(maxsize=1)
def eventos() -> pd.DataFrame:
    e = pd.read_parquet(API / "eventos.parquet")
    st = partidas().set_index("fixture_id").status
    pen = e.fixture_id.map(st).eq("PEN") & (e.minuto >= 120)
    return e[~pen & (e.detalhe != "Missed Penalty")].copy()


@lru_cache(maxsize=1)
def indice() -> pd.DataFrame:
    """Lista de busca: jogadores profissionais (perfis por temporada) + artilheiros das ligas de base (só súmula)."""
    pf = pd.read_parquet(D / "tratados" / "api_perfis_temporada.parquet",
                         columns=["player_id", "jogador", "time", "liga", "pais", "temporada", "minutos"])
    pro = (pf.sort_values(["temporada", "minutos"]).groupby("player_id")
           .agg(jogador=("jogador", "last"), time=("time", "last"), liga=("liga", "last"), pais=("pais", "last"),
                temporadas=("temporada", lambda s: f"{s.min()}-{s.max()}"), minutos=("minutos", "sum"))
           .reset_index().assign(tipo="profissional"))
    p = partidas()
    base_ligas = p[p.liga.str.contains("U17|U20|U-20|U23|Youth", case=False, na=False)]
    g = eventos()
    g = g[(g.tipo == "Goal") & (g.detalhe != "Own Goal") & g.fixture_id.isin(base_ligas.fixture_id) & g.player_id.notna()]
    g = g.merge(base_ligas[["fixture_id", "liga", "pais", "temporada", "mandante_id", "mandante", "visitante"]], on="fixture_id")
    g["time"] = np.where(g.team_id == g.mandante_id, g.mandante, g.visitante)
    base = (g.sort_values("temporada").groupby("player_id")
            .agg(jogador=("player", "last"), time=("time", "last"), liga=("liga", "last"), pais=("pais", "last"),
                 temporadas=("temporada", lambda s: f"{s.min()}-{s.max()}"), gols_base=("fixture_id", "size"))
            .reset_index().assign(tipo="base (só gols)"))
    base = base[~base.player_id.isin(pro.player_id)]
    i = pd.concat([pro, base], ignore_index=True)
    i["player_id"] = i.player_id.astype("int64")
    i["busca"] = (i.jogador.astype(str) + " " + i.time.astype(str)).map(_sem_acento)
    i["rotulo"] = (i.jogador.astype(str) + " | " + i.time.astype(str) + " | " + i.liga.astype(str) + " (" + i.pais.astype(str)
                   + ") " + i.temporadas.astype(str) + " | " + i.tipo)
    return i


def achar(texto: str, limite: int = 300) -> pd.DataFrame:
    i = indice()
    t = _sem_acento(texto).split()
    m = np.ones(len(i), bool)
    for parte in t:
        m &= i.busca.str.contains(parte, regex=False).to_numpy()
    return i[m].sort_values("minutos", ascending=False, na_position="last").head(limite)


def _filtro_jogador(arquivo: str, player_id: int, tipo):
    return ds.dataset(API / arquivo).to_table(filter=ds.field("player_id") == tipo(player_id)).to_pandas()


def jogos_do_jogador(player_id: int, temporadas=None, ligas=None) -> dict:
    """Monta o jogo a jogo do jogador: partida, time, minutos em campo, nota, gols, assistências, placar ao longo do jogo."""
    p = partidas()
    jp = _filtro_jogador("jogadores_partida.parquet", player_id, int)
    jp = jp[jp.games_minutes.fillna(0) > 0].sort_values("games_minutes", ascending=False).drop_duplicates("fixture_id")
    e = eventos()
    gols_ev = e[(e.tipo == "Goal")]
    meus = gols_ev[(gols_ev.player_id == player_id) | (gols_ev.assist_id == player_id)]
    tem_jp = not jp.empty
    if tem_jp:
        base = jp[["fixture_id", "team_id", "games_minutes", "games_substitute", "games_rating"]].rename(
            columns={"games_minutes": "minutos_api", "games_substitute": "reserva", "games_rating": "nota"})
    else:                                                     # base: só sabemos os jogos em que ele marcou
        base = meus[["fixture_id", "team_id"]].drop_duplicates("fixture_id").assign(minutos_api=np.nan, reserva=np.nan, nota=np.nan)
    j = base.merge(p, on="fixture_id")
    if temporadas:
        j = j[j.temporada.isin(temporadas)]
    if ligas:
        j = j[(j.pais + " | " + j.liga).isin(ligas)]
    j = j.sort_values("data").reset_index(drop=True)
    j["casa"] = j.team_id == j.mandante_id
    j["time"] = np.where(j.casa, j.mandante, j.visitante)
    j["adversario"] = np.where(j.casa, j.visitante, j.mandante)
    j["nota"] = pd.to_numeric(j.nota, errors="coerce").replace(0, np.nan)

    ev = e[e.fixture_id.isin(j.fixture_id)]
    gols = ev[ev.tipo == "Goal"].copy()
    gols["t"] = gols.minuto + gols.acrescimo.fillna(0) / 100           # ordena acréscimos dentro do minuto
    linhas, por_estado, faixas = [], [], []
    for jogo in j.itertuples():
        g = gols[gols.fixture_id == jogo.fixture_id].sort_values("t")
        fim = max(90, int(ev[ev.fixture_id == jogo.fixture_id].minuto.max() or 90))
        ent, sai = 0.0, float(fim)
        if tem_jp:
            sub = ev[(ev.fixture_id == jogo.fixture_id) & (ev.tipo == "subst")]
            if jogo.reserva:
                x = sub[sub.assist_id == player_id]
                ent = float(x.minuto.iloc[0]) if len(x) else max(0.0, fim - float(jogo.minutos_api or 0))
            x = sub[sub.player_id == player_id]
            if len(x):
                sai = float(x.minuto.iloc[0])
            verm = ev[(ev.fixture_id == jogo.fixture_id) & (ev.tipo == "Card") & (ev.player_id == player_id)
                      & ev.detalhe.str.contains("Red", na=False)]
            if len(verm):
                sai = min(sai, float(verm.minuto.iloc[0]))
        # placar do time do jogador ao longo do jogo: intervalos entre gols
        marcos = [0.0] + list(g.t) + [float(fim)]
        saldo, s = [], 0
        for k in range(len(marcos) - 1):
            saldo.append(s)
            if k < len(g):
                s += 1 if g.iloc[k].team_id == jogo.team_id else -1
        for k in range(len(marcos) - 1):
            a, b = max(marcos[k], ent), min(marcos[k + 1], sai)
            if b > a and tem_jp:
                est = "ganhando" if saldo[k] > 0 else "perdendo" if saldo[k] < 0 else "empatando"
                por_estado.append((jogo.fixture_id, est, b - a))
        # participação em gols com o placar do momento (antes do gol)
        for k, gol in enumerate(g.itertuples()):
            papel = "gol" if (gol.player_id == player_id and gol.detalhe != "Own Goal") else (
                "assistência" if gol.assist_id == player_id else None)
            if papel and gol.team_id == jogo.team_id:
                est = "ganhando" if saldo[k] > 0 else "perdendo" if saldo[k] < 0 else "empatando"
                faixa = next(r for a, b, r in FAIXAS if a <= gol.minuto <= b)
                linhas.append((jogo.fixture_id, papel, gol.minuto, faixa, est, gol.detalhe,
                               gol.assist_id if papel == "gol" else gol.player_id))
        if tem_jp:
            for a, b, r in FAIXAS:
                fa, fb = a if a == 0 else a - 1, (b if b < 200 else fim)
                faixas.append((jogo.fixture_id, r, max(0.0, min(fb, sai) - max(fa, ent))))
        j.loc[j.fixture_id == jogo.fixture_id, ["entrou", "saiu"]] = [ent, sai]
    part = pd.DataFrame(linhas, columns=["fixture_id", "papel", "minuto", "faixa", "estado", "detalhe", "parceiro_id"])
    est = pd.DataFrame(por_estado, columns=["fixture_id", "estado", "minutos"])
    fx = pd.DataFrame(faixas, columns=["fixture_id", "faixa", "minutos"])
    j["minutos"] = (j.saiu - j.entrou) if tem_jp else np.nan
    j["gols"] = j.fixture_id.map(part[part.papel == "gol"].groupby("fixture_id").size()).fillna(0).astype(int)
    j["assistencias"] = j.fixture_id.map(part[part.papel == "assistência"].groupby("fixture_id").size()).fillna(0).astype(int)
    esc = _filtro_jogador("escalacoes.parquet", player_id, float) if tem_jp else pd.DataFrame()
    return {"jogos": j, "participacoes": part, "estado": est, "faixas": fx, "escalacoes": esc, "tem_minutos": tem_jp}


def nomes_por_id(ids) -> dict:
    ids = [int(i) for i in pd.Series(list(ids)).dropna().unique()]
    if not ids:
        return {}
    t = ds.dataset(API / "eventos.parquet").to_table(columns=["player_id", "player"],
                                                     filter=ds.field("player_id").isin([float(i) for i in ids])).to_pandas()
    return t.dropna().drop_duplicates("player_id").set_index("player_id").player.to_dict()


# ----------------------------------------------------------------------------------------------- painéis
def _sem_dado(ax, titulo, texto):
    ax.axis("off")
    ax.set_title(titulo, fontsize=11, fontweight="bold")
    ax.text(0.5, 0.5, texto, ha="center", va="center", fontsize=9.5, color=TEXTO, wrap=True, transform=ax.transAxes)


def painel_escalacao(ax, dados):
    t = "Onde é escalado (casa na formação)"
    esc = dados["escalacoes"]
    j = dados["jogos"]
    if esc.empty:
        return _sem_dado(ax, t, "Sem escalação na API\n(ligas de base trazem só a súmula)")
    esc = esc[esc.fixture_id.isin(j.fixture_id) & esc.titular & esc.grid.notna()]
    if esc.empty:
        return _sem_dado(ax, t, "Sem grid de escalação\nnos jogos escolhidos")
    todos = ds.dataset(API / "escalacoes.parquet").to_table(
        columns=["fixture_id", "team_id", "titular", "grid"], filter=ds.field("fixture_id").isin(list(esc.fixture_id.unique()))).to_pandas()
    todos = todos[todos.titular & todos.grid.notna()]
    todos[["r", "c"]] = todos.grid.str.split(":", expand=True).astype(int)
    linhas = todos.groupby(["fixture_id", "team_id"]).r.max().rename("R")
    desenho = todos.groupby(["fixture_id", "team_id"]).r.apply(
        lambda r: "-".join(str(int((r == k).sum())) for k in range(2, r.max() + 1))).rename("formacao")
    ncol = todos.groupby(["fixture_id", "team_id", "r"]).c.max().rename("N")
    esc = esc.copy()
    esc[["r", "c"]] = esc.grid.str.split(":", expand=True).astype(int)
    esc = esc.join(linhas, on=["fixture_id", "team_id"]).join(ncol, on=["fixture_id", "team_id", "r"]).join(desenho, on=["fixture_id", "team_id"])
    esc["x"] = 6 + (esc.r - 1) * (92 / (esc.R - 1).clip(lower=1))           # goleiro no 6, última linha perto do 98
    esc["y"] = 80 * (esc.c - 0.5) / esc.N                                     # coluna 1 = esquerda (conferido com laterais)
    esc["x"], esc["y"] = esc.x.round(0), esc.y.round(0)
    pos = esc.groupby(["x", "y"]).agg(n=("fixture_id", "size"), forma=("formacao", lambda s: s.mode().iloc[0] if s.notna().any() else "")).reset_index()
    pos["pct"] = pos.n / pos.n.sum()
    pitch = VerticalPitch(pitch_type="statsbomb", line_color=LINHA, linewidth=1, goal_type="box", pad_top=2, pad_bottom=2)
    pitch.draw(ax=ax)
    pitch.scatter(pos.x, pos.y, s=150 + 2400 * pos.pct, ax=ax, color=AZUL, alpha=0.85, edgecolors="white", linewidth=1.5, zorder=3)
    for l in pos[pos.pct >= 0.03].itertuples():
        pitch.annotate(f"{l.pct:.0%}", (l.x, l.y), ax=ax, ha="center", va="center", fontsize=9, color="white",
                       fontweight="bold", zorder=4)
    top = pos.sort_values("n", ascending=False).iloc[0]
    ax.set_title(t, fontsize=11, fontweight="bold")
    ax.text(0.5, -0.04, f"{len(esc)} jogos como titular | casa mais comum: {top.pct:.0%} (formação {top.forma})\n"
            "posição no desenho tático, não onde ele circula", transform=ax.transAxes, ha="center", va="top", fontsize=8.5, color=TEXTO)


def painel_faixas(ax, dados):
    part, fx = dados["participacoes"], dados["faixas"]
    ordem = [r for *_, r in FAIXAS]
    g = part[part.papel == "gol"].faixa.value_counts().reindex(ordem, fill_value=0)
    a = part[part.papel == "assistência"].faixa.value_counts().reindex(ordem, fill_value=0)
    x = np.arange(len(ordem))
    ax.bar(x, g, color=AZUL, width=0.7, label="gols", edgecolor="white", linewidth=2)
    ax.bar(x, a, bottom=g, color=LARANJA, width=0.7, label="assistências", edgecolor="white", linewidth=2)
    if dados["tem_minutos"] and not fx.empty:
        mins = fx.groupby("faixa").minutos.sum().reindex(ordem, fill_value=0)
        for i, (m, n) in enumerate(zip(mins, g + a)):
            if m > 0:
                ax.text(i, n + 0.05, f"{90 * n / m:.2f}/90".replace(".", ","), ha="center", va="bottom", fontsize=8, color=TEXTO)
    ax.set_xticks(x, ordem)
    ax.set_xlabel("minuto do jogo")
    ax.set_ylabel("gols + assistências")
    ax.yaxis.get_major_locator().set_params(integer=True)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    ax.set_title("Quando participa dos gols", fontsize=11, fontweight="bold")
    if dados["tem_minutos"]:
        ax.text(0.5, -0.2, "número no topo = gols + assistências por 90 minutos jogados naquela faixa",
                transform=ax.transAxes, ha="center", fontsize=8, color=TEXTO)


def painel_placar(ax, dados):
    part, est = dados["participacoes"], dados["estado"]
    n = part.estado.value_counts().reindex(ESTADOS, fill_value=0)
    if dados["tem_minutos"] and not est.empty:
        mins = est.groupby("estado").minutos.sum().reindex(ESTADOS, fill_value=0)
        taxa = (90 * n / mins.replace(0, np.nan)).fillna(0)
        ax.bar(ESTADOS, taxa, color=[COR_ESTADO[e] for e in ESTADOS], width=0.6, edgecolor="white", linewidth=2)
        for i, e in enumerate(ESTADOS):
            ax.text(i, taxa[e], f"{taxa[e]:.2f}".replace(".", ",") + f"\n{n[e]} em {mins[e]:.0f} min",
                    ha="center", va="bottom", fontsize=8.5, color=TEXTO)
        ax.set_ylabel("gols + assistências por 90")
        ax.set_ylim(0, max(0.3, taxa.max() * 1.35))
        ax.set_title("Com o time perdendo, empatando ou ganhando", fontsize=11, fontweight="bold")
        pct = mins / mins.sum()
        ax.text(0.5, -0.2, "minutos em campo: " + " | ".join(f"{e} {pct[e]:.0%}" for e in ESTADOS),
                transform=ax.transAxes, ha="center", fontsize=8, color=TEXTO)
    else:
        ax.bar(ESTADOS, n, color=[COR_ESTADO[e] for e in ESTADOS], width=0.6, edgecolor="white", linewidth=2)
        for i, e in enumerate(ESTADOS):
            ax.text(i, n[e], str(n[e]), ha="center", va="bottom", fontsize=9, color=TEXTO)
        ax.set_ylabel("gols (contagem)")
        ax.yaxis.get_major_locator().set_params(integer=True)
        ax.set_title("Placar no momento do gol", fontsize=11, fontweight="bold")
        ax.text(0.5, -0.2, "sem minutos em campo na base: só contagem, sem taxa por 90",
                transform=ax.transAxes, ha="center", fontsize=8, color=TEXTO)
    ax.set_xlabel("placar do time antes do lance")


def painel_parcerias(ax, dados, nomes):
    part = dados["participacoes"].dropna(subset=["parceiro_id"])
    t = "Parcerias de gol"
    if len(part) < 3:
        extra = "".join(f"\n{nomes.get(r.parceiro_id, '?')} → ele" if r.papel == "gol" else f"\nele → {nomes.get(r.parceiro_id, '?')}"
                        for r in part.itertuples())
        return _sem_dado(ax, t, "Menos de 3 assistências registradas" + extra +
                         ("\n(na base a API quase não registra assistência)" if not dados["tem_minutos"] else ""))
    deu = part[part.papel == "assistência"].parceiro_id.map(nomes).value_counts().head(5)
    rec = part[part.papel == "gol"].parceiro_id.map(nomes).value_counts().head(5)
    rot = [f"ele → {k}" for k in deu.index] + [f"{k} → ele" for k in rec.index]
    val = list(deu.values) + list(rec.values)
    cor = [LARANJA] * len(deu) + [AZUL] * len(rec)
    y = np.arange(len(rot))[::-1]
    ax.barh(y, val, color=cor, height=0.65, edgecolor="white", linewidth=2)
    ax.set_yticks(y, rot, fontsize=8.5)
    for yy, v in zip(y, val):
        ax.text(v + 0.05, yy, str(v), va="center", fontsize=8.5, color=TEXTO)
    ax.xaxis.get_major_locator().set_params(integer=True)
    ax.set_xlabel("gols")
    ax.set_title(t, fontsize=11, fontweight="bold")
    ax.text(0.5, -0.2, "laranja = ele deu a assistência | azul = recebeu a assistência e marcou",
            transform=ax.transAxes, ha="center", fontsize=8, color=TEXTO)


def painel_forma(ax, dados):
    j = dados["jogos"]
    t = "Jogo a jogo"
    if j.nota.notna().sum() < 3:
        return _sem_dado(ax, t, "Sem nota por jogo nesta liga")
    x = np.arange(len(j))
    ax.scatter(x, j.nota, s=12 + 60 * j.minutos.fillna(0) / 90, color=AZUL, alpha=0.6, edgecolors="white", linewidth=0.5, zorder=3)
    ax.plot(x, j.nota.rolling(5, min_periods=3).mean(), color=AZUL, linewidth=2, zorder=4, label="média de 5 jogos")
    gm = j[j.gols > 0]
    ax.scatter(gm.index, gm.nota, s=55, color=VERDE, edgecolors="white", linewidth=0.8, zorder=5, label="jogo com gol")
    viradas = j.temporada.ne(j.temporada.shift()).to_numpy().nonzero()[0]
    for v in viradas[1:]:
        ax.axvline(v - 0.5, color=CINZA, linewidth=0.8, linestyle="--")
    base_y = j.nota.min() - 0.15
    for v in viradas:
        ax.text(v + 0.5, base_y, str(j.temporada.iloc[v]), fontsize=8.5, color=TEXTO, fontweight="bold", va="top")
    ax.set_ylim(base_y - 0.35, j.nota.max() + 0.3)
    ax.set_ylabel("nota da API")
    ax.set_xlabel("jogos em ordem (tamanho = minutos)")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    ax.set_title(t, fontsize=11, fontweight="bold")


def painel_resumo(ax, dados):
    j, part = dados["jogos"], dados["participacoes"]
    ax.axis("off")
    ax.set_title("Resumo", fontsize=11, fontweight="bold")
    g, a = int((part.papel == "gol").sum()), int((part.papel == "assistência").sum())
    pen = int(((part.papel == "gol") & (part.detalhe == "Penalty")).sum())
    if dados["tem_minutos"]:
        m = j.minutos.sum()
        itens = [("Jogos", f"{len(j)}"), ("Como titular", f"{(~j.reserva.astype(bool)).sum()} ({(~j.reserva.astype(bool)).mean():.0%})"),
                 ("Minutos", f"{m:,.0f}".replace(",", ".")), ("Gols", f"{g} ({pen} de pênalti)"), ("Assistências", f"{a}"),
                 ("Gols + assist. por 90", f"{90 * (g + a) / m:.2f}".replace(".", ",") if m else "-"),
                 ("Nota média", f"{j.nota.mean():.2f}".replace(".", ",") if j.nota.notna().any() else "-"),
                 ("Ligas", f"{j.liga.nunique()}")]
    else:
        itens = [("Jogos com gol", f"{j.fixture_id.nunique()}"), ("Gols", f"{g} ({pen} de pênalti)"),
                 ("Minutos", "não existem na súmula da base")]
        for k, (lg, n) in enumerate(j.groupby(j.liga + " " + j.temporada.astype(str)).size().sort_index().items()):
            itens.append(("  " + lg if k else "Jogos com gol por liga:  " + lg, f"{n}"))
    for k, (rot, val) in enumerate(itens):
        y = 0.92 - k * 0.115
        ax.text(0.02, y, rot, fontsize=9.5, color="#5f6368", transform=ax.transAxes, va="center")
        ax.text(0.98, y, val, fontsize=10.5, color="#202124", fontweight="bold", ha="right", transform=ax.transAxes, va="center", wrap=True)
        ax.plot([0.02, 0.98], [y - 0.055, y - 0.055], color="#e8eaed", linewidth=0.8, transform=ax.transAxes)


def relatorio(player_id: int, temporadas=None, ligas=None, rotulo: str | None = None):
    """Figura de 6 painéis + o jogo a jogo. Devolve (fig, dados).
    rotulo: troca o nome do jogador no título e esconde os nomes dos parceiros (para publicar garotos da base sem nome)."""
    dados = jogos_do_jogador(int(player_id), temporadas, ligas)
    j = dados["jogos"]
    if j.empty:
        raise ValueError("Nenhum jogo do jogador com esses filtros.")
    nomes = nomes_por_id(dados["participacoes"].parceiro_id)
    if rotulo:
        nomes = {k: "companheiro" for k in nomes}
    linha = indice().set_index("player_id").reindex([int(player_id)]).iloc[0]
    fig = plt.figure(figsize=(18, 12.5))
    gs = fig.add_gridspec(2, 3, width_ratios=[0.8, 1.1, 1.1], hspace=0.45, wspace=0.28, top=0.9, bottom=0.1, left=0.04, right=0.98)
    painel_escalacao(fig.add_subplot(gs[:, 0]), dados)
    painel_faixas(fig.add_subplot(gs[0, 1]), dados)
    painel_placar(fig.add_subplot(gs[0, 2]), dados)
    painel_parcerias(fig.add_subplot(gs[1, 1]), dados, nomes)
    if dados["tem_minutos"]:
        painel_forma(fig.add_subplot(gs[1, 2]), dados)
    else:
        painel_resumo(fig.add_subplot(gs[1, 2]), dados)
    times = " / ".join(pd.unique(j.time.iloc[::-1]))[:70]
    fig.suptitle(f"{rotulo or linha.jogador} | {times}", fontsize=16, fontweight="bold", y=0.985)
    sub = (f"{j.data.min():%m/%Y} a {j.data.max():%m/%Y} | {len(j)} jogos | " +
           ("relatório sem coordenadas: escalação, súmula e totais por jogo" if dados["tem_minutos"] else
            "base: só os gols da súmula (sem escalação, minutos ou assistências)"))
    fig.text(0.5, 0.945, sub, ha="center", fontsize=10.5, color=TEXTO)
    fig.text(0.01, 0.002, "Dados: API-Football. Sem dado de evento não há mapa de passes, chutes ou dribles: aqui só entra o que a escalação "
             "e a súmula registram.", fontsize=8, color="#5f6368")
    return fig, dados


def salvar(fig, nome: str):
    SAIDA.mkdir(parents=True, exist_ok=True)
    caminho = SAIDA / f"{_sem_acento(nome).replace(' ', '_')[:100]}.png"
    fig.savefig(caminho, dpi=150, bbox_inches="tight", facecolor="white")
    return caminho


# ----------------------------------------------------------------------------------------------- painel com botões
def painel():
    import ipywidgets as w
    from IPython.display import display

    estilo = {"description_width": "90px"}
    busca = w.Text(placeholder="nome do jogador ou do time (3 letras ou mais)", description="Buscar:", style=estilo,
                   layout=w.Layout(width="480px"))
    lista = w.Select(options=[], description="Jogador:", rows=8, style=estilo, layout=w.Layout(width="900px"))
    temps = w.SelectMultiple(options=[], description="Temporadas:", rows=6, style=estilo, layout=w.Layout(width="260px"))
    ligas = w.SelectMultiple(options=[], description="Ligas:", rows=6, style=estilo, layout=w.Layout(width="420px"))
    gravar = w.Checkbox(value=False, description="Salvar PNG", indent=False)
    tabela = w.Checkbox(value=False, description="Ver jogo a jogo (tabela)", indent=False)
    bt = w.Button(description="Gerar relatório", button_style="success", layout=w.Layout(width="190px"))
    status, saida = w.HTML(), w.Output()

    def ao_buscar(_=None):
        if len(busca.value.strip()) < 3:
            return
        r = achar(busca.value)
        lista.options = [(l.rotulo, int(l.player_id)) for l in r.itertuples()]
        status.value = f"<i>{len(r)} encontrados</i>"

    def ao_escolher(_=None):
        if lista.value is None:
            return
        pid = int(lista.value)
        jp = _filtro_jogador("jogadores_partida.parquet", pid, int)
        fx = set(jp.fixture_id) if not jp.empty else set(
            eventos()[(eventos().player_id == pid) & (eventos().tipo == "Goal")].fixture_id)
        p = partidas()[partidas().fixture_id.isin(fx)]
        temps.options = sorted(p.temporada.unique(), reverse=True)
        temps.value = tuple(temps.options)
        ligas.options = sorted((p.pais + " | " + p.liga).unique())
        ligas.value = tuple(ligas.options)

    def ao_gerar(_=None):
        saida.clear_output()
        with saida:
            if lista.value is None:
                print("Escolha um jogador."); return
            fig, dados = relatorio(int(lista.value), list(temps.value), list(ligas.value))
            if tabela.value:
                cols = ["data", "liga", "temporada", "time", "adversario", "gols_m", "gols_v", "minutos", "nota", "gols", "assistencias"]
                display(dados["jogos"][cols])
            if gravar.value:
                print("Salvo em:", salvar(fig, f"sem_eventos_{lista.label.split(' | ')[0]}_{min(temps.value)}_{max(temps.value)}"))
            plt.show()

    busca.observe(ao_buscar, names="value")
    lista.observe(ao_escolher, names="value")
    bt.on_click(ao_gerar)
    cab = w.HTML("<h3 style='margin:4px 0;color:#1a73e8'>Relatório do jogador sem dados de evento (API-Football)</h3>"
                 "<div style='color:#5f6368'>Busque o jogador → escolha temporadas e ligas → Gerar relatório. "
                 "Profissional: escalação + súmula + nota. Base (Copinha, sub-20, sub-17): só os gols da súmula.</div>")
    display(w.VBox([cab, busca, status, lista, w.HBox([temps, ligas, w.VBox([tabela, gravar, bt])]), saida]))
