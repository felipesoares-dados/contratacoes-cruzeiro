"""Perfil de jogador por posição nas equipes do Artur Jorge (Braga 2022-24, Botafogo 2024, Al-Rayyan 2024-26, Cruzeiro 2026).

Entrada (coletada por coletar_artur_jorge.py): dados/brutos/ogol_artur/{jogos_artur_jorge.csv, elenco.csv, perfil.csv, jogos/*.csv}
Para cada jogador e clube-temporada conta só os jogos em que o Artur Jorge era o técnico (data + adversário da lista dele) e calcula:
minutos, % dos minutos possíveis, titularidade, nota (quando o ogol tem), gols e a mesma coisa com os outros técnicos da temporada.
"Usado de rotina" = 40% ou mais dos minutos possíveis; "reserva" = menos de 15%. Os dois limiares são provisórios.
Depois resume por posição (idade, altura, pé, nacionalidade, uso) e compara os alvos do Cruzeiro (alvos_futuros.csv) com o perfil.

Saída: relatorios/perfil_artur_jorge.xlsx. É descritivo: mostra o TIPO de jogador que ele usa, não o estilo de jogo
(passes, pressão, xG não existem no ogol) e não prevê sucesso.
"""
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

PASTA = Path(__file__).resolve().parent.parent
A = PASTA / "dados" / "brutos" / "ogol_artur"
R = PASTA / "relatorios"
LIMIAR_ROTINA = 40.0
LIMIAR_RESERVA = 15.0
COMPS_BASE = {"S20", "S17", "CSP", "S23", "S19", "S15"}


def clube_do_jogo(comp, data):
    if re.search(r"AFC|Catar|QSL|Emir", comp):
        return "Al-Rayyan"
    if re.search(r"Português|Portugal|Allianz|Conference|Europa League|UEFA", comp):
        return "Braga"
    return "Botafogo" if data < "2025-06-01" else "Cruzeiro"


def temporada(clube, data):
    if clube == "Braga":
        return "2022/23" if data < "2023-07-01" else "2023/24"
    if clube == "Al-Rayyan":
        return "2024/25" if data < "2025-07-01" else "2025/26"
    return "2024" if clube == "Botafogo" else "2026"


PREFIXOS = [("goleiro", "Goleiro"), ("lateral direito", "Lateral direito"), ("lateral esquerdo", "Lateral esquerdo"),
            ("zagueiro", "Zagueiro"), ("volante", "Volante"), ("meia central", "Meia central"), ("meia ofensivo", "Meia ofensivo"),
            ("ponta", "Ponta"), ("centroavante", "Centroavante"), ("2º atacante", "Segundo atacante"), ("meia", "Meia"),
            ("defensor", "Defensor (sem lado)")]


def grupo_posicao(p):
    """O perfil do ogol traz a posição principal seguida das alternativas ('Zagueiro Lateral Esquerdo'): vale a primeira."""
    p = (p or "").lower().strip()
    for pref, grupo in PREFIXOS:
        if p.startswith(pref):
            return grupo
    return "Sem posição"


def carregar():
    art = pd.read_csv(A / "jogos_artur_jorge.csv")
    art["clube"] = [clube_do_jogo(c, d) for c, d in zip(art.competicao, art.data)]
    art["temporada"] = [temporada(c, d) for c, d in zip(art.clube, art.data)]
    el = pd.read_csv(A / "elenco.csv")
    perf = pd.read_csv(A / "perfil.csv")
    arqs = sorted((A / "jogos").glob("*.csv"))
    jg = pd.concat([pd.read_csv(f) for f in arqs], ignore_index=True)
    return art, el, perf, jg


def calcular(art, el, perf, jg):
    mapa = {(d, a): (c, t) for d, a, c, t in zip(art.data, art.adversario, art.clube, art.temporada)}
    jg = jg[~jg.competicao.isin(COMPS_BASE)].copy()
    jg["do_artur"] = [(d, a) in mapa for d, a in zip(jg.data, jg.adversario)]
    # jogos de cada clube-temporada do Artur (para o total possível)
    possiveis = art.groupby(["clube", "temporada"]).size().rename("jogos_artur").reset_index()
    linhas = []
    for (link, clube, temp, epoca), g in el.assign(k=1).groupby(["link", "clube", "temporada", "epoca"]):
        jj = jg[(jg.ogol == link) & (jg.epoca_id == epoca)]
        # jogos do Artur nesse clube-temporada: mesma data e mesmo adversário da lista dele
        ja = jj[np.array([mapa.get((d, a)) == (clube, temp) for d, a in zip(jj.data, jj.adversario)], dtype=bool)]
        usado = ja[~ja.nao_utilizado.astype(bool)]
        nj = int(possiveis[(possiveis.clube == clube) & (possiveis.temporada == temp)].jogos_artur.iloc[0])
        primeira = ja.data.min() if len(ja) else None
        datas_clube = art[(art.clube == clube) & (art.temporada == temp)].data
        nj_desde = int((datas_clube >= primeira).sum()) if primeira else nj
        out = jj[~jj.do_artur & ~jj.nao_utilizado.astype(bool)]
        outros = out[np.array([(("rayyan" in str(e).lower()) if clube == "Al-Rayyan" else (clube.lower()[:4] in str(e).lower())) for e in out.equipe], dtype=bool)]
        linhas.append({
            "link": link, "jogador": g.jogador.iloc[0], "clube": clube, "temporada": temp,
            "jogos_possiveis": nj, "jogos": len(usado), "relacionado": len(ja), "minutos": int(usado.minutos.sum()),
            "pct_minutos": round(usado.minutos.sum() / (nj * 90) * 100, 1),
            "pct_minutos_desde_chegada": round(usado.minutos.sum() / (max(nj_desde, 1) * 90) * 100, 1), "titular": int(usado.titular.astype(bool).sum()),
            "pct_titular": round(usado.titular.astype(bool).mean() * 100, 0) if len(usado) else None,
            "nota_media": round(usado.nota.mean(), 2) if usado.nota.notna().sum() >= 3 else None,
            "gols": int(usado.gols.sum()), "amarelos": int(usado.amarelo.astype(bool).sum()),
            "min_outros_tecnicos": int(outros.minutos.sum()),
            "meio_temp": pd.to_datetime(art[(art.clube == clube) & (art.temporada == temp)].data).median(),
        })
    d = pd.DataFrame(linhas)
    d = d.merge(el[["link", "clube", "temporada", "posicao_ogol"]].drop_duplicates(["link", "clube", "temporada"]), on=["link", "clube", "temporada"], how="left")
    d = d.merge(perf, on="link", how="left")
    d["posicao"] = [grupo_posicao(p if isinstance(p, str) else o) for p, o in zip(d.posicao_perfil, d.posicao_ogol)]
    d["idade"] = ((d.meio_temp - pd.to_datetime(d.nascimento)).dt.days / 365.25).round(1)
    d["brasileiro"] = d.nacionalidade.eq("Brasil")
    d["papel"] = ["Rotina" if p >= LIMIAR_ROTINA else ("Reserva" if p < LIMIAR_RESERVA else "Rodízio") for p in d.pct_minutos]
    d.loc[d.jogos == 0, "papel"] = "Não jogou com ele"
    return d[d.jogos > 0].reset_index(drop=True), possiveis


def por_posicao(d):
    base = d[d.posicao != "Sem posição"]
    def resumo(x):
        return pd.Series({
            "Jogadores (clube-temporada)": len(x), "Clubes": x.clube.nunique(),
            "Idade mediana": round(x.idade.median(), 1), "Idade P25": round(x.idade.quantile(.25), 1), "Idade P75": round(x.idade.quantile(.75), 1),
            "Idade mín": round(x.idade.min(), 1), "Idade máx": round(x.idade.max(), 1), "Altura mín": x.altura_cm.min(), "Altura máx": x.altura_cm.max(),
            "Altura mediana (cm)": x.altura_cm.median(), "Altura P25": x.altura_cm.quantile(.25), "Altura P75": x.altura_cm.quantile(.75),
            "% canhoto": round((x.pe == "Canhoto").mean() * 100, 0) if x.pe.notna().any() else None,
            "% brasileiro": round(x.brasileiro.mean() * 100, 0),
            "% dos minutos (mediana)": x.pct_minutos.median(), "% titular (mediana)": x.pct_titular.median(),
            "Nota média (mediana)": x.nota_media.median() if x.nota_media.notna().any() else None,
        })
    rot = base[base.papel.isin(["Rotina", "Rodízio"])].groupby("posicao").apply(resumo, include_groups=False).reset_index()
    res = base[base.papel == "Reserva"].groupby("posicao").apply(resumo, include_groups=False).reset_index()
    return rot, res


def por_posicao_clube(d):
    """Mesmo perfil por posição e clube (usados: 15% ou mais dos minutos possíveis): se as medianas são parecidas entre os clubes, o Artur tem um tipo fixo
    para a posição; se variam muito, ele se adapta ao elenco que encontra."""
    base = d[d.papel.isin(["Rotina", "Rodízio"]) & (d.posicao != "Sem posição")]
    g = base.groupby(["posicao", "clube"]).agg(
        jogadores=("jogador", "size"), idade_mediana=("idade", "median"), altura_mediana=("altura_cm", "median"),
        pct_canhoto=("pe", lambda s: round((s == "Canhoto").mean() * 100, 0)), pct_brasileiro=("brasileiro", lambda s: round(s.mean() * 100, 0)),
        pct_minutos=("pct_minutos", "median"), nota=("nota_media", "median")).round(1).reset_index()
    cons = g[g.jogadores >= 2].groupby("posicao").agg(
        clubes_com_2_ou_mais=("clube", "nunique"),
        variacao_idade_anos=("idade_mediana", lambda s: round(s.max() - s.min(), 1)),
        variacao_altura_cm=("altura_mediana", lambda s: round(s.max() - s.min(), 1))).reset_index()
    return g, cons


def continuidade(d):
    g = d[d.papel.isin(["Rotina", "Rodízio"])].groupby(["link", "jogador"]).agg(
        clubes=("clube", lambda s: " / ".join(sorted(set(s)))), n_clubes=("clube", "nunique"),
        temporadas=("temporada", lambda s: ", ".join(s)), minutos=("minutos", "sum"), posicao=("posicao", "first")).reset_index()
    return g[g.n_clubes >= 2].sort_values("minutos", ascending=False)


def perfil_alvo(sessao, link):
    r = sessao.get(link, timeout=40)
    time.sleep(3)
    t = BeautifulSoup(r.text, "html.parser").get_text(" ", strip=True)
    nasc = re.search(r"Data de Nascimento (\d{4}-\d\d-\d\d)", t)
    pe = re.search(r"Pé preferencial (\w+)", t)
    alt = re.search(r"(\d{3}) cm", t)
    return (pd.Timestamp(nasc.group(1)) if nasc else None), (pe.group(1) if pe else None), (int(alt.group(1)) if alt else None)


def alvos(rot, sessao):
    csv = PASTA / "dados" / "manuais" / "alvos_futuros.csv"
    if not csv.exists():
        return pd.DataFrame()
    t = pd.read_csv(csv, sep=";")
    out = []
    for r in t.to_dict("records"):
        pos = r["Posição"].capitalize() if isinstance(r["Posição"], str) else ""
        pos = {"Lateral direito": "Lateral direito", "Lateral esquerdo": "Lateral esquerdo"}.get(pos, pos)
        nasc, pe, alt = perfil_alvo(sessao, r["ogol"])
        idade = round((pd.Timestamp("2027-01-04") - nasc).days / 365.25, 1) if nasc is not None else None
        p = rot[rot.posicao == pos]
        if p.empty:
            out.append({"Alvo": r["Jogador"], "Posição": pos, "Observação": "posição sem base no perfil"})
            continue
        p = p.iloc[0]
        def dentro(v, lo, hi, tol=2):
            if v is None:
                return "sem dado"
            return "dentro" if lo <= v <= hi else ("perto (até %d de diferença)" % tol if lo - tol <= v <= hi + tol else "fora")
        out.append({"Alvo": r["Jogador"], "Posição": pos, "Idade": idade,
                    "Idade dos usados (P25–P75)": f"{p['Idade P25']}–{p['Idade P75']}", "Idade vs faixa": dentro(idade, p["Idade P25"], p["Idade P75"]), "Idade mín–máx dos usados": f"{p['Idade mín']}–{p['Idade máx']}",
                    "Altura (cm)": alt, "Altura dos usados (P25–P75)": f"{p['Altura P25']}–{p['Altura P75']}",
                    "Altura vs faixa": dentro(alt, p["Altura P25"], p["Altura P75"]), "Altura mín–máx dos usados": f"{p['Altura mín']}–{p['Altura máx']}",
                    "Pé": pe, "% canhoto entre os usados": p["% canhoto"], "Jogadores na base da comparação": int(p["Jogadores (clube-temporada)"])})
    return pd.DataFrame(out)


def estilo(path):
    wb = load_workbook(path)
    for ws in wb.worksheets:
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F3864")
            c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.freeze_panes = "A2"
        for col in ws.columns:
            w = max(len(str(c.value)) if c.value is not None else 0 for c in col[:60])
            ws.column_dimensions[col[0].column_letter].width = min(max(10, w + 2), 60)
    ws = wb["Leia primeiro"]
    ws.column_dimensions["A"].width = 120
    for row in ws.iter_rows():
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(path)


def main():
    art, el, perf, jg = carregar()
    d, possiveis = calcular(art, el, perf, jg)
    rot, res = por_posicao(d)
    cont = continuidade(d)
    pc, cons = por_posicao_clube(d)
    sessao = requests.Session()
    sessao.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) estudo-contratacoes-cruzeiro", "Accept-Language": "pt-BR,pt;q=0.9"})
    al = alvos(rot, sessao)
    # validação: minutos dos jogadores devem somar ~ jogos * 90 * 11 (mais prorrogação)
    val = d.groupby(["clube", "temporada"]).agg(jogadores=("jogador", "size"), minutos=("minutos", "sum"), jogos=("jogos_possiveis", "first")).reset_index()
    val["minutos esperados (jogos x 990)"] = val.jogos * 990
    val["diferença %"] = ((val.minutos / val["minutos esperados (jogos x 990)"] - 1) * 100).round(1)
    texto = [
        "PERFIL DOS JOGADORES DO ARTUR JORGE (ogol) — descritivo, não prevê sucesso",
        "",
        "O que mede: idade, altura, pé, nacionalidade e uso (minutos, titularidade, nota) dos jogadores nos jogos em que o Artur Jorge era técnico: Braga 2022/23 e 2023/24, Botafogo 2024, Al-Rayyan 2024/25 e 2025/26, Cruzeiro 2026.",
        f"Papéis (limiares provisórios): Rotina = {LIMIAR_ROTINA:.0f}% ou mais dos minutos possíveis; Reserva = menos de {LIMIAR_RESERVA:.0f}%; Rodízio = entre os dois.",
        "O que NÃO mede: estilo de jogo (passes, pressão, posse, xG e dados físicos não existem no ogol). 'Encaixe no modelo' aqui significa só parecer com quem ele usa de rotina.",
        "Cuidados: poucos jogadores por posição; ligas diferentes (Portugal, Brasil, Catar); a nota do ogol não existe em todas as ligas; idade no meio da passagem dele no clube-temporada.",
        "Validação: aba 'Conferência' compara os minutos somados com jogos x 990 (11 jogadores x 90 min).",
        "Fixo ou adapta: compara o perfil (idade e altura) de quem ele usa de rotina em cada posição ENTRE os clubes. Variação pequena = tipo fixo para a posição; grande = adapta ao elenco. Só conta clube com 2 ou mais jogadores na posição.",
        "Abas: Perfil por posição (usados = Rotina + Rodízio, 15% ou mais), Padrão por clube, Fixo ou adapta,Perfil reservas, Jogadores (uma linha por jogador e clube-temporada), Continuidade (jogou de rotina em 2 ou mais clubes dele), Alvos (Vitinho e Lorenzo contra o perfil), Conferência.",
    ]
    arq = R / "perfil_artur_jorge.xlsx"
    with pd.ExcelWriter(arq, engine="openpyxl") as w:
        pd.DataFrame({"Leia primeiro": texto}).to_excel(w, sheet_name="Leia primeiro", index=False)
        rot.to_excel(w, sheet_name="Perfil por posição", index=False)
        pc.to_excel(w, sheet_name="Padrão por clube", index=False)
        cons.to_excel(w, sheet_name="Fixo ou adapta", index=False)
        res.to_excel(w, sheet_name="Perfil reservas", index=False)
        d.drop(columns=["link", "meio_temp"]).to_excel(w, sheet_name="Jogadores", index=False)
        cont.drop(columns=["link"]).to_excel(w, sheet_name="Continuidade", index=False)
        al.to_excel(w, sheet_name="Alvos", index=False)
        val.to_excel(w, sheet_name="Conferência", index=False)
    estilo(arq)
    d.to_csv(A / "jogadores_artur_jorge.csv", index=False)
    print(val.to_string(index=False))
    print(rot.to_string(index=False))
    print(cont.head(15).to_string(index=False))
    print(al.to_string(index=False))


if __name__ == "__main__":
    main()
