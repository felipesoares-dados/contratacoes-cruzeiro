"""Comparar dois jogadores escolhidos pelo nome (Passo 14 e página 3 do Power BI).

Cada jogador entra uma vez, com TODAS as temporadas de liga que temos dele somadas; o filtro de temporada é opcional e separado
para cada um. A posição no gráfico é a % que ele supera entre as campanhas de jogadores da mesma função na Série A 2018-2026
(900+ min), com o nível da liga descontado temporada por temporada. Em "foi driblado" e "faltas cometidas" a escala é virada:
melhor sempre à direita (ou para fora). Base: scripts/montar_base_jogadores.py.
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from .config import D, R
from .gemeos import COR_GEMEO, COR_JOGADOR, METRICAS, TEXTO_FRACO, _pool, _sem_acento, _slug, figura_comparacao

SAIDA = R / "comparar"
GRUPOS = {
    "Ataque": {"gols_p90": "Gols", "chutes_p90": "Finalizações"},
    "Criação e passe": {"assistencias_p90": "Assistências", "passes_decisivos_p90": "Passes para finalização", "passes_p90": "Passes",
                        "passes_certos_pct": "% de passes certos"},
    "Drible e duelo": {"dribles_tentados_p90": "Dribles tentados", "dribles_certos_pct": "% de dribles certos",
                       "faltas_sofridas_p90": "Faltas sofridas", "duelos_p90": "Duelos disputados", "duelos_ganhos_pct": "% de duelos ganhos"},
    "Defesa": {"desarmes_padj": "Desarmes (corrigido pela posse)", "interceptacoes_padj": "Interceptações (corrigido pela posse)",
               "bloqueios_p90": "Bloqueios", "driblado_p90": "Foi driblado (menos é melhor)", "faltas_cometidas_p90": "Faltas cometidas (menos é melhor)"},
    "Geral": {"nota": "Nota média da API-Football"},
}
INVERTIDAS = {"driblado_p90", "faltas_cometidas_p90"}
PLURAL = {"Lateral/Ala": "laterais", "Zagueiro": "zagueiros", "Volante": "volantes", "Meia": "meias", "Ponta": "pontas", "Centroavante": "centroavantes",
          "Goleiro": "goleiros"}


def carregar_temporadas() -> pd.DataFrame:
    """Uma linha por jogador, clube, liga e temporada (sem copas)."""
    return pd.read_parquet(D / "tratados" / "jogador_temporadas.parquet")


def _anos(anos) -> str:
    """[2018, 2019, 2020, 2023] -> '2018-2020, 2023'"""
    a, out = sorted({int(x) for x in anos}), []
    for x in a:
        if out and x == out[-1][1] + 1:
            out[-1][1] = x
        else:
            out.append([x, x])
    return ", ".join(str(i) if i == f else f"{i}-{f}" for i, f in out)


def _clubes(t: pd.DataFrame) -> list[str]:
    """Clubes do mais recente para o mais antigo, sem repetir ('Remo' e 'remo' são o mesmo)."""
    vistos = {}
    for c in t.sort_values(["temporada", "minutos"], ascending=False).time.astype(str):
        if c.lower() not in vistos or c > vistos[c.lower()] and vistos[c.lower()][0].isupper() is False:
            vistos[c.lower()] = c
    return [c if c[0].isupper() else c.title() for c in vistos.values()]


def _curto(clubes: list[str], n: int = 4) -> str:
    return ", ".join(clubes[:n]) + (f" e mais {len(clubes) - n}" if len(clubes) > n else "")


def _maioria(t: pd.DataFrame, col: str):
    return t.dropna(subset=[col]).groupby(col).minutos.sum().idxmax()


def _posicao(t: pd.DataFrame) -> tuple[str, str]:
    funcao = _maioria(t, "funcao")
    u = t[(t.funcao == funcao) & ~t.posicao.isin(["Lateral/Ala", "Lateral (lado ?)"])]
    return funcao, (_maioria(u, "posicao") if len(u) else "Lateral")


def jogadores(temps: pd.DataFrame) -> pd.DataFrame:
    """Lista para escolher: uma linha por jogador (índice = player_id)."""
    t = temps.sort_values(["temporada", "minutos"], ascending=False)
    g = t.groupby("player_id", sort=False)
    j = pd.DataFrame({"jogador": g.jogador.first(), "minutos": g.minutos.sum(), "de": g.temporada.min(), "ate": g.temporada.max()})
    pares = t.assign(time=t.time.astype(str)).drop_duplicates(["player_id", "time"])
    j["clubes"] = pares.groupby("player_id").time.agg(lambda c: _curto(list({x.lower(): x for x in c[::-1]}.values())[::-1], 3))
    j["busca"] = (t.assign(b=t.jogador.astype(str) + " " + t.time.astype(str) + " " + t.liga.astype(str) + " " + t.pais.astype(str)).drop_duplicates(["player_id", "b"])
                  .groupby("player_id").b.agg(" ".join)).map(_sem_acento)
    periodo = np.where(j.de == j.ate, j.ate.astype(str), j.de.astype(str) + "-" + j.ate.astype(str))
    j["rotulo"] = j.jogador.astype(str) + " | " + j.clubes + " | " + periodo + " | " + j.minutos.round().astype(int).astype(str) + " min"
    return j.sort_values(["ate", "minutos"], ascending=False)


def filtrar(jog: pd.DataFrame, texto: str) -> pd.DataFrame:
    """Jogadores em que aparecem todas as palavras digitadas (nome, clube ou liga), sem ligar para acento."""
    ok = pd.Series(True, index=jog.index)
    for p in _sem_acento(texto).split():
        ok &= jog.busca.str.contains(p, regex=False)
    return jog[ok]


def escolher(jog: pd.DataFrame, texto: str) -> int:
    """player_id de "Lorenzo Cuiaba". Com mais de um resultado, usa o de mais minutos e avisa."""
    q = filtrar(jog, texto).sort_values("minutos", ascending=False)
    if q.empty:
        raise ValueError(f"Nenhum jogador encontrado para '{texto}'.")
    if len(q) > 1:
        print(f"'{texto}': {len(q)} jogadores; usando {q.rotulo.iloc[0]}. Outros: " + "; ".join(q.rotulo.iloc[1:4]))
    return int(q.index[0])


def juntar(temps: pd.DataFrame, pid: int, anos=None) -> pd.Series:
    """O jogador em uma linha só: soma todas as temporadas, ou só as de `anos`."""
    todas = temps[temps.player_id == pid]
    t = todas[todas.temporada.isin(list(anos))] if anos else todas
    if t.empty:
        raise ValueError(f"{todas.jogador.iloc[-1] if len(todas) else pid}: sem dados em {_anos(anos) if anos else 'nenhuma temporada'}. "
                         f"Temporadas disponíveis: {_anos(todas.temporada) if len(todas) else '-'}.")
    ult = todas.sort_values(["temporada", "minutos"]).iloc[-1]
    r = {"player_id": pid, "jogador": str(ult.jogador), "time": _curto(_clubes(t)), "liga": _curto(list(dict.fromkeys(t.sort_values("temporada", ascending=False).liga.astype(str)))),
         "pais": ult.pais, "temporada": _anos(t.temporada), "minutos": t.minutos.sum(), "jogos": t.jogos.sum(), "titular_em": t.titular_em.sum(),
         "idade_hoje": ult.idade_hoje, "nacionalidade": ult.nacionalidade, "altura_cm": ult.altura_cm, "pool_serie_a": False,
         "nivel_ajustado": bool(t.minutos[t.nivel_ajustado].sum() >= 0.9 * t.minutos.sum())}
    r["funcao"], r["posicao"] = _posicao(todas)                  # função da carreira: o filtro de temporada não muda o grupo de comparação
    for m in METRICAS:
        for c in (m, f"eq_{m}"):
            v, w = t[c].astype(float), t[f"w_{m}"].astype(float)
            ok = v.notna() & (w > 0)
            r[c] = float((v[ok] * w[ok]).sum() / w[ok].sum()) if ok.any() else np.nan
        medido = t.minutos[t[f"w_{m}"] > 0]
        r[f"desde_{m}"] = _anos(t.temporada[t[f"w_{m}"] > 0]) if len(medido) and medido.sum() < 0.9 * t.minutos.sum() else None
    n = t.temporada.nunique()
    minutos = f"{r['minutos']:,.0f}".replace(",", ".")
    r["descricao"] = f"{r['time']} | {r['temporada']} ({n} temporada{'s' if n > 1 else ''}) | {r['posicao']} | {minutos} min"
    return pd.Series(r)


def preparar(temps: pd.DataFrame, a: int, b: int, anos_a=None, anos_b=None) -> tuple[pd.DataFrame, int, int]:
    """Base só com o grupo de comparação e os dois jogadores já somados (linhas -1 e -2), para as figuras e a tabela."""
    pool = temps[temps.pool_serie_a].copy()
    for m in METRICAS:                                           # campanha com a métrica mal medida pela API não serve de referência nela
        pool.loc[pool.fora_ref.str.contains(m, regex=False), f"eq_{m}"] = np.nan
    dois = pd.DataFrame([juntar(temps, a, anos_a), juntar(temps, b, anos_b)], index=[-1, -2])
    for i in dois.index:
        ref = pool[pool.funcao == dois.at[i, "funcao"]]
        for m in METRICAS:
            x, v = dois.at[i, f"eq_{m}"], ref[f"eq_{m}"].dropna()
            dois.loc[i, f"pa_{m}"] = np.nan if pd.isna(x) else 100 * float((v <= x).mean())
    return pd.concat([pool, dois.infer_objects()]), -1, -2


def _pct(base: pd.DataFrame, linha: pd.Series, m: str) -> float:
    """% dos jogadores da mesma função na Série A 2018-2026 que ele supera de fato (empate não conta como superar)."""
    v, x = _pool(base, linha)[f"eq_{m}"].dropna().to_numpy(float), linha[f"eq_{m}"]
    if pd.isna(x) or not len(v):
        return np.nan
    return 100 * float((v > x + 1e-9).mean() if m in INVERTIDAS else (v < x - 1e-9).mean())


def _valor(linha: pd.Series, m: str) -> str:
    v = linha[m]
    if pd.isna(v):
        return "sem dado"
    return (f"{v:.0f}%" if m.endswith("_pct") else f"{v:.1f}" if m == "passes_p90" else f"{v:.2f}").replace(".", ",")


def _lacunas(a: pd.Series, b: pd.Series) -> str:
    """Aviso das métricas que a API não mediu em todas as temporadas escolhidas."""
    nomes = {m: n.replace(" (corrigido pela posse)", "").replace(" (menos é melhor)", "") for g in GRUPOS.values() for m, n in g.items()}
    out = []
    for n, r in zip(_nomes(a, b), (a, b)):
        x = {}
        for m in METRICAS:
            d = r.get(f"desde_{m}")
            if isinstance(d, str):
                x.setdefault(d or "nenhuma temporada", []).append(nomes[m].lower())
        out += [f"{n}: {', '.join(v)} só com dados de {k}." for k, v in x.items()]
    return "Dados incompletos na API. " + " ".join(out) if out else ""


def _linha(r: pd.Series) -> str:
    idade = f", {r.idade_hoje:.0f} anos" if pd.notna(r.idade_hoje) else ""
    return f"{r.posicao}, {r.time}, {r.temporada}, {r.minutos:,.0f} min".replace(f"{r.minutos:,.0f}", f"{r.minutos:,.0f}".replace(",", ".")) + idade


def _nomes(a: pd.Series, b: pd.Series) -> tuple[str, str]:
    return (str(a.jogador), str(b.jogador)) if a.jogador != b.jogador else (f"{a.jogador} ({a.temporada})", f"{b.jogador} ({b.temporada})")


def tabela(base: pd.DataFrame, ia: int, ib: int) -> pd.DataFrame:
    a, b = base.loc[ia], base.loc[ib]
    na, nb = _nomes(a, b)
    out = []
    for grupo, mets in GRUPOS.items():
        for m, nome in mets.items():
            pa, pb = _pct(base, a, m), _pct(base, b, m)
            l = {"Grupo": grupo, "Métrica": nome}
            for n, r, p in [(na, a, pa), (nb, b, pb)]:
                l[n] = _valor(r, m)
                l[f"{n}: melhor que"] = "–" if np.isnan(p) else f"{p:.0f}% dos {PLURAL.get(r.funcao, 'jogadores')}"
            l["Quem vai melhor"] = "–" if np.isnan(pa - pb) else "parecidos" if abs(pa - pb) < 10 else (na if pa > pb else nb)
            out.append(l)
    return pd.DataFrame(out)


def figura(base: pd.DataFrame, ia: int, ib: int):
    """Uma linha por métrica, um ponto por jogador; mais à direita = melhor."""
    a, b = base.loc[ia], base.loc[ib]
    na, nb = _nomes(a, b)
    fig, ax = plt.subplots(figsize=(12, 10))
    y, ticks, rot = 0.0, [], []
    for grupo, mets in GRUPOS.items():
        ax.text(-0.01, y, grupo.upper(), transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=10, fontweight="bold")
        y += 1
        for m, nome in mets.items():
            pa, pb = _pct(base, a, m), _pct(base, b, m)
            ax.plot([pa, pb], [y, y], color="#c9ced6", lw=3, zorder=1)
            ax.scatter([pa], [y], s=120, color=COR_JOGADOR, edgecolor="white", zorder=3)
            ax.scatter([pb], [y], s=110, color=COR_GEMEO, edgecolor="white", marker="D", zorder=3)
            ticks.append(y); rot.append(nome); y += 1
        y += 0.4
    ax.set_yticks(ticks, rot, fontsize=10); ax.set_ylim(y - 0.4, -0.8); ax.set_xlim(-2, 102); ax.tick_params(axis="y", length=0)
    ax.set_xticks([0, 25, 50, 75, 100], ["0\n(pior)", "25", "50\n(meio)", "75", "100\n(melhor)"])
    ax.axvline(50, color="#9aa0a6", lw=1, ls="--", zorder=0); ax.grid(False); ax.spines[["top", "right", "left"]].set_visible(False)
    fig.suptitle(f"{na} x {nb}", x=0.02, ha="left", fontsize=18, fontweight="bold", y=0.985)
    for k, (n, r, cor, mk) in enumerate([(na, a, COR_JOGADOR, "o"), (nb, b, COR_GEMEO, "D")]):
        yy = 0.937 - 0.027 * k
        fig.add_artist(Line2D([0.03], [yy + 0.005], marker=mk, color=cor, markersize=10, ls=""))
        fig.text(0.045, yy, f"{n}: {_linha(r)}", fontsize=11)
    avisos = []
    if a.funcao != b.funcao:
        avisos.append("Funções diferentes: cada um é medido contra a própria função.")
    if not (a.nivel_ajustado and b.nivel_ajustado):
        avisos.append("Parte das ligas não tem ajuste de nível: o jogador pode parecer melhor do que é.")
    if min(a.minutos, b.minutos) < 900:
        avisos.append("Um dos dois tem menos de 900 minutos: números instáveis.")
    ref = PLURAL.get(a.funcao, "jogadores") if a.funcao == b.funcao else "jogadores da mesma função"
    fig.text(0.02, 0.012, f"Como ler: 80 = melhor que 80% dos {ref} da Série A de 2018 a 2026 (900+ min), já descontado o nível da liga. Mais à direita é sempre melhor.\n"
             + (" ".join(avisos) + " " if avisos else "") + "Fonte: API-Football.\n" + _lacunas(a, b), fontsize=9, color=TEXTO_FRACO, wrap=True)
    fig.tight_layout(rect=(0, 0.06, 1, 0.905))
    return fig


def figura_area(base: pd.DataFrame, ia: int, ib: int):
    """Gráfico de área (radar) com a mesma escala do gráfico de pontos: mais para fora = melhor."""
    from mplsoccer import Radar

    a, b = base.loc[ia], base.loc[ib]
    na, nb = _nomes(a, b)
    mets = {m: nome for g in GRUPOS.values() for m, nome in g.items()}
    n = len(mets)
    rotulos = [x.replace(" (corrigido pela posse)", "").replace(" (menos é melhor)", "\n(menos é melhor)").replace("Nota média da API-Football", "Nota média\n(API-Football)")
               .replace("Passes para finalização", "Passes para\nfinalização") for x in mets.values()]
    va, vb = ([_pct(base, r, m) for m in mets] for r in (a, b))
    faltam = [f"{nm}: {mets[m].lower()}" for nm, v in ((na, va), (nb, vb)) for m, x in zip(mets, v) if np.isnan(x)]
    radar = Radar(rotulos, [0] * n, [100] * n, round_int=[True] * n, num_rings=4, ring_width=1, center_circle_radius=1)
    fig, ax = plt.subplots(figsize=(11, 11.6))
    radar.setup_axis(ax=ax)
    radar.draw_circles(ax=ax, facecolor="#f3f4f6", edgecolor="#d1d5db")
    _, _, ca, cb = radar.draw_radar_compare(np.nan_to_num(va), np.nan_to_num(vb), ax=ax, kwargs_radar={"facecolor": COR_JOGADOR, "alpha": 0.40},
                                            kwargs_compare={"facecolor": COR_GEMEO, "alpha": 0.40})
    for v, cor, mk in ((ca, COR_JOGADOR, "o"), (cb, COR_GEMEO, "D")):
        ax.plot(*np.vstack([v, v[:1]]).T, color=cor, lw=2.2, zorder=4)
        ax.scatter(v[:, 0], v[:, 1], s=55, color=cor, marker=mk, edgecolor="white", zorder=5)
    radar.draw_range_labels(ax=ax, fontsize=8, color=TEXTO_FRACO)
    radar.draw_param_labels(ax=ax, fontsize=11)
    fig.suptitle(f"{na} x {nb}: gráfico de área", x=0.02, ha="left", fontsize=18, fontweight="bold", y=0.985)
    for k, (nm, l, cor, mk) in enumerate([(na, a, COR_JOGADOR, "o"), (nb, b, COR_GEMEO, "D")]):
        yy = 0.942 - 0.024 * k
        fig.add_artist(Line2D([0.03], [yy + 0.005], marker=mk, color=cor, markersize=10, ls=""))
        fig.text(0.045, yy, f"{nm}: {_linha(l)}", fontsize=11)
    ref = PLURAL.get(a.funcao, "jogadores") if a.funcao == b.funcao else "jogadores da mesma função"
    fig.text(0.02, 0.012, f"Como ler: mais para fora é sempre melhor. 80 = melhor que 80% dos {ref} da Série A de 2018 a 2026 (900+ min), já descontado o nível da liga.\n"
             "Compare ponta por ponta; o tamanho total da área não é uma nota. " + (f"Sem dado, desenhado no zero: {'; '.join(faltam)}. " if faltam else "")
             + "Fonte: API-Football.\n" + _lacunas(a, b), fontsize=9, color=TEXTO_FRACO, wrap=True)
    fig.subplots_adjust(left=0.04, right=0.96, top=0.90, bottom=0.07)
    return fig


def ano_a_ano(temps: pd.DataFrame, pid: int) -> pd.DataFrame:
    """O que entra na soma: temporadas, clubes, minutos, gols e assistências por 90 e nota."""
    t = temps[temps.player_id == pid].sort_values(["temporada", "minutos"], ascending=[False, False])
    return pd.DataFrame({"Temporada": t.temporada, "Clube": t.time.astype(str), "Liga": t.liga.astype(str), "Jogos": t.jogos.astype(int), "Minutos": t.minutos.round().astype(int),
                         "Gols por 90": t.gols_p90.round(2), "Assistências por 90": t.assistencias_p90.round(2), "Nota": t.nota.round(2)})


def painel(temps: pd.DataFrame, a: str = "", b: str = "", devolver: bool = False):
    """Botões: escolha os dois jogadores; sem mexer no filtro, vale tudo o que temos de cada um."""
    import ipywidgets as w
    from IPython.display import clear_output, display

    jog, TODAS = jogadores(temps), "Todas as temporadas"
    est, meia = {"description_width": "80px"}, w.Layout(width="49%")
    busca = [w.Text(value=v, placeholder="nome, clube ou liga", description=f"Jogador {k}:", style=est, layout=meia) for k, v in (("A", a), ("B", b))]
    lista = [w.Select(options=[], rows=7, layout=meia) for _ in "AB"]
    filtro = [w.SelectMultiple(options=[TODAS], value=[TODAS], rows=6, description="Temporadas:", style=est, layout=meia) for _ in "AB"]
    curvas = w.Checkbox(value=False, description="Mostrar também as curvas de distribuição (figura do Power BI)", indent=False, layout=w.Layout(width="430px"))
    gravar = w.Checkbox(value=False, description="Salvar as figuras em PNG", indent=False)
    botao = w.Button(description="Comparar", button_style="primary", icon="exchange", layout=w.Layout(width="200px"))
    saida, aviso = w.Output(), w.HTML()

    def temporadas(k):
        pid = lista[k].value
        t = temps[temps.player_id == pid].groupby("temporada").agg(time=("time", lambda c: ", ".join(dict.fromkeys(c.astype(str)))), m=("minutos", "sum")).sort_index(ascending=False)
        filtro[k].options = [(TODAS, TODAS)] + [(f"{ano} | {l.time} | {l.m:.0f} min", ano) for ano, l in t.iterrows()]
        filtro[k].value = [TODAS]

    def atualizar(k):
        q = filtrar(jog, busca[k].value)
        lista[k].options = list(zip(q.rotulo.head(300), q.index[:300]))
        if len(q):
            lista[k].index = 0
        temporadas(k)
        aviso.value = (f"<span style='color:{TEXTO_FRACO}'>Jogador {'AB'[k]}: {len(q)} encontrados (mostra até 300). Para filtrar, clique numa temporada; "
                       "Ctrl + clique marca mais de uma.</span>")

    def anos(k):
        v = [x for x in filtro[k].value if x != TODAS]
        return v if v and TODAS not in filtro[k].value else None

    def gerar(*_):
        with saida:
            clear_output(wait=True)
            pa, pb, aa, ab = lista[0].value, lista[1].value, anos(0), anos(1)
            if pa is None or pb is None:
                print("Escolha um jogador em cada lista."); return
            if pa == pb and aa == ab:
                print("É o mesmo jogador nas mesmas temporadas: troque um dos dois ou filtre temporadas diferentes."); return
            base, ia, ib = preparar(temps, pa, pb, aa, ab)
            nome = f"{_slug(base.loc[ia].jogador)}_x_{_slug(base.loc[ib].jogador)}"
            for sufixo, fig in (("", figura(base, ia, ib)), ("_area", figura_area(base, ia, ib))):
                if gravar.value:
                    SAIDA.mkdir(parents=True, exist_ok=True)
                    arq = SAIDA / f"{nome}{sufixo}.png"
                    fig.savefig(arq, dpi=150, bbox_inches="tight", facecolor="white"); print("Salvo em:", arq)
                display(fig); plt.close(fig)
            display(tabela(base, ia, ib).style.hide(axis="index"))
            if curvas.value:
                print("Nesta figura a escala é a do Power BI: 100 = maior número, inclusive em faltas cometidas e foi driblado.")
                f2 = figura_comparacao(base, ia, ib, METRICAS); display(f2); plt.close(f2)

    for k in (0, 1):
        busca[k].observe(lambda _, k=k: atualizar(k), names="value")
        lista[k].observe(lambda _, k=k: temporadas(k), names="value")
        atualizar(k)
    botao.on_click(gerar)
    caixa = w.VBox([w.HBox(busca), w.HBox(lista), w.HBox(filtro), aviso, w.HBox([botao, curvas, gravar]), saida])
    caixa.controles = {"busca": busca, "lista": lista, "filtro": filtro, "botao": botao, "saida": saida, "curvas": curvas}
    if devolver:
        return caixa                                # só para testes
    display(caixa)
