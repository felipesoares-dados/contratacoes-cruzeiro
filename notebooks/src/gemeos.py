r"""Ferramenta de gêmeos (Passo 12): achar jogadores com características parecidas para o scout avaliar.

Não prevê se o jogador vai dar certo: só ordena quem tem o perfil mais parecido nas métricas escolhidas.
Base: dados/tratados/gemeos_base.parquet (scripts/montar_base_gemeos.py).

Uso no notebook:
    from src.gemeos import carregar_base, painel
    base = carregar_base()
    painel(base)                      # busca + filtros + botões (precisa de ipywidgets)
Ou sem botões:
    t = buscar_gemeos(base, achar(base, "Kaiki", 2026), METRICAS)
    figura_comparacao(base, achar(base, "Kaiki", 2026), t.index[0], METRICAS)
"""
from __future__ import annotations

import re
import unicodedata

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.gridspec import GridSpec
from scipy.stats import gaussian_kde

from .config import D, R

SAIDA = R / "gemeos"
COR_JOGADOR = "#1f5fbf"       # azul: o jogador escolhido
COR_GEMEO = "#e8710a"         # laranja: o gêmeo (azul x laranja continua distinguível para daltônicos)
CINZA_CURVA = "#d9dde3"
TEXTO = "#1f2933"
TEXTO_FRACO = "#6b7280"

METRICAS = ["gols_p90", "assistencias_p90", "chutes_p90", "passes_decisivos_p90", "passes_p90", "desarmes_padj",
            "interceptacoes_padj", "bloqueios_p90", "duelos_p90", "dribles_tentados_p90", "driblado_p90",
            "faltas_sofridas_p90", "faltas_cometidas_p90", "passes_certos_pct", "duelos_ganhos_pct", "dribles_certos_pct", "nota"]
NOMES = {"gols_p90": "Gols", "assistencias_p90": "Assistências", "chutes_p90": "Chutes", "passes_decisivos_p90": "Passes decisivos",
         "passes_p90": "Passes", "desarmes_padj": "Desarmes (posse)", "interceptacoes_padj": "Interceptações (posse)",
         "bloqueios_p90": "Bloqueios", "duelos_p90": "Duelos", "dribles_tentados_p90": "Dribles tentados", "driblado_p90": "Foi driblado",
         "faltas_sofridas_p90": "Faltas sofridas", "faltas_cometidas_p90": "Faltas cometidas", "passes_certos_pct": "% passe certo",
         "duelos_ganhos_pct": "% duelos ganhos", "dribles_certos_pct": "% drible certo", "nota": "Nota"}
UNIDADE = {m: "por 90" for m in METRICAS} | {"desarmes_padj": "por 90, posse ajustada", "interceptacoes_padj": "por 90, posse ajustada",
                                             "passes_certos_pct": "%", "duelos_ganhos_pct": "%", "dribles_certos_pct": "%", "nota": "nota API"}
COMPARAR = {"Mesma posição (lado do lateral conta)": "posicao", "Mesma função (laterais dos dois lados)": "funcao"}


# ----------------------------------------------------------------------------------------------- dados
def carregar_base() -> pd.DataFrame:
    b = pd.read_parquet(D / "tratados" / "gemeos_base.parquet")
    b["busca"] = (b.jogador.astype(str) + " " + b.time.astype(str) + " " + b.liga.astype(str) + " " + b.pais.astype(str)).map(_sem_acento)
    b["rotulo"] = (b.jogador.astype(str) + " | " + b.time.astype(str) + " | " + b.liga.astype(str) + " " + b.temporada.astype(str)
                   + " | " + b.posicao.astype(str) + " | " + b.minutos.round().astype(int).astype(str) + " min")
    return b


def _sem_acento(s: str) -> str:
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()


def achar(base: pd.DataFrame, texto: str, temporada: int | None = None) -> int:
    """Índice da linha do jogador (a temporada com mais minutos, se não informar)."""
    q = base[base.busca.str.contains(_sem_acento(texto), regex=False)]
    if temporada is not None:
        q = q[q.temporada == temporada]
    if q.empty:
        raise ValueError(f"Nenhum jogador encontrado para '{texto}'")
    return int(q.minutos.idxmax())


def buscar_gemeos(base: pd.DataFrame, idx: int, metricas: list[str], comparar: str = "posicao", temporadas=(2025, 2026),
                  min_minutos: int = 900, idade_max: float | None = None, paises=None, so_nivel_ajustado: bool = False,
                  n: int = 10) -> pd.DataFrame:
    """Gêmeos do jogador da linha `idx`: distância = raiz da média dos quadrados das diferenças de percentil."""
    alvo = base.loc[idx]
    c = base[(base.player_id != alvo.player_id) & (base.minutos >= min_minutos)]
    chave = "funcao" if (comparar == "posicao" and alvo.posicao == "Lateral (lado ?)") else comparar
    c = c[c[chave] == alvo[chave]]
    if temporadas:
        c = c[c.temporada.isin(list(temporadas))]
    if idade_max:
        c = c[c.idade_hoje <= idade_max]
    if paises:
        c = c[c.pais.isin(list(paises))]
    if so_nivel_ajustado:
        c = c[c.nivel_ajustado]
    pa = [f"pa_{m}" for m in metricas]
    a = alvo[pa].to_numpy(dtype=float)
    dif = c[pa].to_numpy(dtype=float) - a
    validas = (~np.isnan(dif)).sum(axis=1)
    with np.errstate(invalid="ignore"):
        dist = np.sqrt(np.nanmean(dif ** 2, axis=1))
    c = c.assign(distancia=dist, metricas_usadas=validas)
    c = c[c.metricas_usadas >= max(3, int(0.6 * len(metricas)))]
    c = c.sort_values("distancia").drop_duplicates("player_id").head(n)

    def diferencas(row):
        d = pd.Series(row[pa].to_numpy(dtype=float) - a, index=metricas).dropna()
        d = d[d.abs() >= 20].sort_values(key=np.abs, ascending=False).head(3)
        return ", ".join(f"{'+' if v > 0 else '−'} {NOMES[m].lower()}" for m, v in d.items()) or "nada acima de 20 pontos"

    t = pd.DataFrame({"jogador": c.jogador, "time": c.time, "liga": c.liga, "país": c.pais, "temporada": c.temporada,
                      "posição": c.posicao, "idade": c.idade_hoje.round(1), "minutos": c.minutos.round().astype(int),
                      "parecido (%)": (100 - c.distancia).round(0), "nota (percentil Série A)": c.pa_nota.round(0),
                      "nível da liga ajustado": c.nivel_ajustado.map({True: "sim", False: "não"}),
                      "maiores diferenças (gêmeo x jogador)": [diferencas(r) for _, r in c.iterrows()]}, index=c.index)
    t.insert(0, "ranking", np.arange(1, len(t) + 1))
    return t


# ----------------------------------------------------------------------------------------------- figura
def _pool(base: pd.DataFrame, alvo: pd.Series) -> pd.DataFrame:
    return base[base.pool_serie_a & (base.funcao == alvo.funcao)]


def _fmt(m: str, v: float) -> str:
    if pd.isna(v):
        return "–"
    if m.endswith("_pct"):
        return f"{v:.0f}%"
    return f"{v:.2f}"


def _cabecalho(r: pd.Series) -> str:
    """Linha sob o nome; o comparador (src/comparar.py) manda `descricao` quando soma várias temporadas."""
    d = r.get("descricao")
    inicio = d if isinstance(d, str) else f"{r.time} | {r.liga} ({r.pais}) {r.temporada} | {r.posicao} | {r.minutos:.0f} min"
    return f"{inicio} | {r.idade_hoje:.0f} anos" if pd.notna(r.idade_hoje) else inicio


def figura_comparacao(base: pd.DataFrame, idx: int, idx_gemeo: int, metricas: list[str], parecido: float | None = None,
                      pool: pd.DataFrame | None = None, rotulo_pool: str | None = None):
    """Radar (percentis) + curva de cada métrica na Série A + cartões. Azul = jogador, laranja = gêmeo."""
    from mplsoccer import Radar

    a, g = base.loc[idx], base.loc[idx_gemeo]
    pool = _pool(base, a) if pool is None else pool[pool.funcao == a.funcao]
    n = len(metricas)
    fig = plt.figure(figsize=(18, 3.6 + 0.55 * n), facecolor="white")
    gs = GridSpec(3, 2, figure=fig, height_ratios=[1.0, 0.55 * n + 2.4, 1.0], width_ratios=[1, 1.1], hspace=0.18, wspace=0.32, top=0.98, bottom=0.04)

    # cabeçalho
    tam = 11 if len(_cabecalho(a)) + len(_cabecalho(g)) <= 190 else 9      # muitos clubes: letra menor para os dois lados não se encontrarem
    ax = fig.add_subplot(gs[0, :]); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.text(0, 0.95, str(a.jogador), fontsize=22, fontweight="bold", color=COR_JOGADOR, va="top")
    ax.text(0, 0.50, _cabecalho(a),
            fontsize=tam, color=TEXTO, va="top")
    ax.text(1, 0.95, str(g.jogador), fontsize=22, fontweight="bold", color=COR_GEMEO, va="top", ha="right")
    ax.text(1, 0.50, _cabecalho(g),
            fontsize=tam, color=TEXTO, va="top", ha="right")
    sub = f"parecido {parecido:.0f}% | " if parecido is not None else ""
    rot = rotulo_pool or "Série A 2018-2026 (900+ min), com o nível da liga descontado"
    ax.text(0.5, 0.0, f"{sub}{n} métricas | percentil contra {rot}, na função {a.funcao} (n={len(pool)})",
            fontsize=10, color=TEXTO_FRACO, ha="center", va="bottom")
    ax.plot([0, 1], [-0.12, -0.12], color=TEXTO_FRACO, lw=0.8, transform=ax.transAxes, clip_on=False)

    # radar
    axr = fig.add_subplot(gs[1, 0])
    params = [NOMES[m] for m in metricas]
    va = np.nan_to_num(a[[f"pa_{m}" for m in metricas]].to_numpy(dtype=float), nan=0)
    vg = np.nan_to_num(g[[f"pa_{m}" for m in metricas]].to_numpy(dtype=float), nan=0)
    radar = Radar(params, [0] * n, [100] * n, round_int=[True] * n, num_rings=4, ring_width=1, center_circle_radius=1)
    radar.setup_axis(ax=axr)
    radar.draw_circles(ax=axr, facecolor="#f3f4f6", edgecolor="#d1d5db")
    radar.draw_radar_compare(va, vg, ax=axr, kwargs_radar={"facecolor": COR_JOGADOR, "alpha": 0.55},
                             kwargs_compare={"facecolor": COR_GEMEO, "alpha": 0.55})
    radar.draw_range_labels(ax=axr, fontsize=7, color=TEXTO_FRACO)
    radar.draw_param_labels(ax=axr, fontsize=9.5, color=TEXTO)
    axr.set_title(f"Percentil (0 = menor {'da Série A' if rotulo_pool is None else 'do grupo'}, 100 = maior)", fontsize=10, color=TEXTO_FRACO, pad=4)

    # curvas (distribuição da Série A na função) com os dois jogadores marcados
    sg = gs[1, 1].subgridspec(n + 1, 1, hspace=0.15, height_ratios=[0.6] + [1] * n)
    axl = fig.add_subplot(sg[0]); axl.axis("off")
    axl.text(0.30, 0.3, f"Distribuição {'na Série A' if rotulo_pool is None else 'no grupo de comparação'} (cinza)", fontsize=9, color=TEXTO_FRACO, ha="center")
    axl.text(0.91, 0.3, "valor e percentil", fontsize=9, color=TEXTO_FRACO, ha="center")
    for i, m in enumerate(metricas):
        axk = fig.add_subplot(sg[i + 1])
        v = pool[f"eq_{m}"].dropna().to_numpy(dtype=float)
        xa, xg = a[f"eq_{m}"], g[f"eq_{m}"]
        lo, hi = np.nanpercentile(v, [1, 99])
        lo, hi = np.nanmin([lo, xa, xg]), np.nanmax([hi, xa, xg])
        pad = (hi - lo) * 0.05 or 0.1
        xs = np.linspace(lo - pad, hi + pad, 300)
        ys = gaussian_kde(v)(xs) if len(np.unique(v)) > 2 else np.zeros_like(xs)
        axk.fill_between(xs, ys, color=CINZA_CURVA, lw=0)
        for x, cor in [(xa, COR_JOGADOR), (xg, COR_GEMEO)]:
            if pd.notna(x):
                axk.axvline(x, color=cor, lw=2.2, ymax=0.92)
        axk.set_xlim(xs[0], xs[-1] + (xs[-1] - xs[0]) * 0.55)
        axk.set_ylim(0, ys.max() * 1.15 if ys.max() > 0 else 1)
        axk.set_yticks([]); axk.set_xticks([])
        for s in axk.spines.values():
            s.set_visible(False)
        axk.text(-0.01, 0.35, NOMES[m], transform=axk.transAxes, ha="right", fontsize=9.5, color=TEXTO)
        pa_a, pa_g = a[f"pa_{m}"], g[f"pa_{m}"]
        axk.text(0.70, 0.35, "●", transform=axk.transAxes, color=COR_JOGADOR, fontsize=9)
        axk.text(0.72, 0.35, f"{_fmt(m, xa)}  P{pa_a:.0f}" if pd.notna(pa_a) else "–", transform=axk.transAxes, fontsize=9, color=TEXTO)
        axk.text(0.85, 0.35, "●", transform=axk.transAxes, color=COR_GEMEO, fontsize=9)
        axk.text(0.87, 0.35, f"{_fmt(m, xg)}  P{pa_g:.0f}" if pd.notna(pa_g) else "–", transform=axk.transAxes, fontsize=9, color=TEXTO)

    # cartões
    cards = [("Minutos", f"{a.minutos:.0f}", f"{g.minutos:.0f}"), ("Jogos (titular)", f"{a.jogos:.0f} ({a.titular_em:.0f})", f"{g.jogos:.0f} ({g.titular_em:.0f})"),
             ("Idade hoje", f"{a.idade_hoje:.1f}", f"{g.idade_hoje:.1f}"),
             ("Altura", f"{a.altura_cm:.0f} cm" if pd.notna(a.altura_cm) else "–", f"{g.altura_cm:.0f} cm" if pd.notna(g.altura_cm) else "–"),
             ("Nota (bruta)", f"{a.nota:.2f}", f"{g.nota:.2f}"),
             ("Nível da liga ajustado", "sim" if a.nivel_ajustado else "NÃO", "sim" if g.nivel_ajustado else "NÃO"),
             ("Nacionalidade", str(a.nacionalidade), str(g.nacionalidade))]
    sc = gs[2, :].subgridspec(1, len(cards), wspace=0.12)
    for i, (rot, va_, vg_) in enumerate(cards):
        axc = fig.add_subplot(sc[i]); axc.set_xticks([]); axc.set_yticks([])
        axc.set_facecolor("#f8fafc")
        for s in axc.spines.values():
            s.set_color("#e5e7eb")
        axc.spines["top"].set_color(COR_JOGADOR); axc.spines["top"].set_linewidth(3)
        axc.text(0.5, 0.80, rot.upper(), ha="center", fontsize=8, color=TEXTO_FRACO, transform=axc.transAxes)
        axc.text(0.5, 0.47, va_, ha="center", fontsize=13, fontweight="bold", color=COR_JOGADOR, transform=axc.transAxes)
        axc.text(0.5, 0.15, vg_, ha="center", fontsize=11, color=COR_GEMEO, transform=axc.transAxes)
    fig.text(0.5, 0.005, "Fonte: API-Football (estudo). Lista para o olho do scout: mostra características parecidas, não prevê desempenho.",
             ha="center", fontsize=8, color=TEXTO_FRACO)
    return fig


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", _sem_acento(s)).strip("_")


def salvar(base: pd.DataFrame, idx: int, tabela: pd.DataFrame, fig=None, idx_gemeo: int | None = None) -> list:
    """Salva a lista (CSV para Excel: ; e vírgula decimal) e a figura em relatorios/gemeos/."""
    SAIDA.mkdir(parents=True, exist_ok=True)
    a = base.loc[idx]
    nome = f"gemeos_{_slug(a.jogador)}_{a.temporada}"
    arquivos = [SAIDA / f"{nome}.csv"]
    tabela.to_csv(arquivos[0], sep=";", decimal=",", index=False, encoding="utf-8-sig")
    if fig is not None and idx_gemeo is not None:
        arquivos.append(SAIDA / f"{nome}_x_{_slug(base.loc[idx_gemeo].jogador)}.png")
        fig.savefig(arquivos[-1], dpi=150, bbox_inches="tight", facecolor="white")
    return arquivos


# ----------------------------------------------------------------------------------------------- painel
def painel(base: pd.DataFrame):
    import ipywidgets as w
    from IPython.display import clear_output, display

    estilo = {"description_width": "130px"}
    lay = w.Layout(width="95%")
    busca = w.Text(placeholder="Digite jogador, clube ou liga (sem acento funciona)", description="Buscar:", style=estilo, layout=lay)
    btn_busca = w.Button(description="Buscar", icon="search")
    jogador = w.Select(options=[], rows=8, description="Jogador:", style=estilo, layout=lay)
    comparar = w.Dropdown(options=list(COMPARAR), description="Comparar com:", style=estilo, layout=w.Layout(width="60%"))
    temporadas = w.SelectMultiple(options=sorted(base.temporada.unique()), value=(2025, 2026), rows=5,
                                  description="Temporadas dos gêmeos:", style=estilo)
    paises = w.SelectMultiple(options=sorted(base.pais.dropna().unique()), rows=7, description="Países (vazio = todos):", style=estilo)
    min_min = w.IntSlider(value=900, min=450, max=3000, step=90, description="Minutos ≥", style=estilo, layout=w.Layout(width="60%"))
    idade = w.IntSlider(value=40, min=17, max=40, description="Idade hoje ≤", style=estilo, layout=w.Layout(width="60%"))
    ajust = w.Checkbox(value=False, description="Só ligas com nível ajustado", indent=False)
    metricas = w.SelectMultiple(options=[(NOMES[m], m) for m in METRICAS], value=tuple(METRICAS), rows=9, description="Métricas:",
                                style=estilo, layout=w.Layout(width="60%"))
    n = w.IntSlider(value=10, min=3, max=30, description="Nº de gêmeos", style=estilo, layout=w.Layout(width="60%"))
    btn_gemeos = w.Button(description="Buscar gêmeos", button_style="primary", icon="users", layout=w.Layout(width="220px"))
    gemeo = w.Dropdown(options=[], description="Comparar com:", style=estilo, layout=w.Layout(width="70%"))
    btn_fig = w.Button(description="Gerar radar + curvas", button_style="info", icon="bar-chart", layout=w.Layout(width="220px"))
    btn_salvar = w.Button(description="Salvar lista e figura", button_style="success", icon="save", layout=w.Layout(width="220px"))
    out_tab, out_fig, aviso = w.Output(), w.Output(), w.HTML()
    estado = {"tabela": None, "fig": None}

    def atualizar_lista(*_):
        q = base
        if busca.value.strip():
            q = q[q.busca.str.contains(_sem_acento(busca.value.strip()), regex=False)]
        else:
            q = q[q.temporada == base.temporada.max()]
        q = q.sort_values("minutos", ascending=False).head(300)
        jogador.options = list(zip(q.rotulo, q.index))
        aviso.value = f"<span style='color:{TEXTO_FRACO}'>{len(q)} resultados (até 300, mais minutos primeiro)</span>"

    def rodar_gemeos(*_):
        if jogador.value is None:
            aviso.value = "<b style='color:#c62828'>Escolha um jogador na lista.</b>"; return
        t = buscar_gemeos(base, jogador.value, list(metricas.value), COMPARAR[comparar.value], temporadas.value, min_min.value,
                          idade.value if idade.value < 40 else None, paises.value or None, ajust.value, n.value)
        estado["tabela"] = t
        gemeo.options = [(f"{r.ranking}. {r.jogador} | {r.time} {r.temporada} | parecido {r['parecido (%)']:.0f}%", i) for i, r in t.iterrows()]
        with out_tab:
            clear_output()
            if t.empty:
                print("Nenhum gêmeo com esses filtros."); return
            display(t.style.hide(axis="index").background_gradient(subset=["parecido (%)"], cmap="Blues")
                    .format({"idade": "{:.1f}", "parecido (%)": "{:.0f}", "nota (percentil Série A)": "{:.0f}"}))
        aviso.value = (f"<span style='color:{TEXTO_FRACO}'>Alvo: <b>{base.loc[jogador.value].rotulo}</b> | "
                       f"{len(metricas.value)} métricas. Escolha um gêmeo e gere o radar.</span>")

    def rodar_fig(*_):
        if gemeo.value is None:
            aviso.value = "<b style='color:#c62828'>Busque os gêmeos primeiro.</b>"; return
        par = estado["tabela"].loc[gemeo.value, "parecido (%)"]
        with out_fig:
            clear_output(wait=True)
            fig = figura_comparacao(base, jogador.value, gemeo.value, list(metricas.value), par)
            estado["fig"] = fig
            display(fig); plt.close(fig)

    def rodar_salvar(*_):
        if estado["tabela"] is None:
            aviso.value = "<b style='color:#c62828'>Nada para salvar ainda.</b>"; return
        arqs = salvar(base, jogador.value, estado["tabela"], estado["fig"], gemeo.value if estado["fig"] is not None else None)
        aviso.value = "Salvo: " + " | ".join(str(a.relative_to(R.parent)) for a in arqs)

    btn_busca.on_click(atualizar_lista); busca.on_submit(atualizar_lista) if hasattr(busca, "on_submit") else None
    busca.observe(lambda ch: atualizar_lista() if len(ch["new"]) >= 3 or ch["new"] == "" else None, names="value")
    btn_gemeos.on_click(rodar_gemeos); btn_fig.on_click(rodar_fig); btn_salvar.on_click(rodar_salvar)
    atualizar_lista()
    titulo = w.HTML("<h3 style='margin:4px 0;color:#1f5fbf'>Gêmeos | jogadores com características parecidas</h3>"
                    "<span style='color:#6b7280'>Para o scout avaliar: não prevê desempenho. Percentis contra a Série A 2018-2026 na mesma função, "
                    "com o nível da liga descontado.</span>")
    filtros = w.HBox([w.VBox([comparar, min_min, idade, n, ajust]), w.VBox([temporadas, paises])])
    display(w.VBox([titulo, w.HBox([busca, btn_busca]), jogador, filtros, metricas, btn_gemeos, aviso, out_tab,
                    w.HBox([gemeo, btn_fig, btn_salvar]), out_fig]))
