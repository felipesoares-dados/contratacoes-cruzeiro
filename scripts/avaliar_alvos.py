"""Aplica o retrato do jogador ideal a alvos futuros do Cruzeiro.

Entrada: dados/manuais/alvos_futuros.csv  (Jogador;ogol;Posição;Grupo;Clube atual;Tipo de negócio;Valor (M €);Estágio;Fonte;Observação)
Para cada alvo o script lê no ogol a página do jogador e os jogos das temporadas dos 2 anos anteriores à chegada prevista,
calcula as mesmas métricas "Antes" usadas nas contratações da gestão e checa os 3 critérios do retrato:
  compra paga (não empréstimo nem livre), idade até 24 anos na chegada, brasileiro.
Tipo de negócio "A definir" fica como "sem informação" e não conta nem a favor nem contra.
Também mostra onde o alvo cai em relação à mediana de Sucesso, Meio-termo e Fracasso (minutos e nota antes).

Saída: relatorios/alvos_futuros.xlsx  (e dados/brutos/ogol_alvos/ com os jogos lidos).
É um retrato descritivo (amostra de 25 jogadores comparáveis, 5 sucessos), não uma previsão de sucesso.
Para incluir outro alvo: acrescente uma linha em alvos_futuros.csv (link do ogol da página do jogador) e rode de novo.
"""
import re
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ogol_jogos as og            # noqa: E402  (reaproveita ler_pagina, HEADERS, ESPERA)
import retrato_ideal as ri         # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
R = PASTA / "relatorios"
SAIDA = PASTA / "dados" / "brutos" / "ogol_alvos"
CHEGADA = pd.Timestamp("2027-01-04")          # abertura da janela da CBF (Mix Vale, 09/12/2026)
HOJE = pd.Timestamp("2026-12-17")


def perfil(sessao, link):
    """Nascimento, nacionalidade e posição da página do jogador no ogol."""
    r = sessao.get(link, timeout=40)
    time.sleep(og.ESPERA)
    t = BeautifulSoup(r.text, "html.parser").get_text(" ", strip=True)
    nasc = re.search(r"Data de Nascimento (\d{4}-\d\d-\d\d)", t)
    nac = re.search(r"Nacionalidade (.+?) País de Nascimento", t)
    pos = re.search(r"Posição (.+?) Pé preferencial", t)
    return {"nascimento": pd.Timestamp(nasc.group(1)) if nasc else None, "nacionalidade": nac.group(1).strip() if nac else None,
            "posicao_ogol": pos.group(1).strip() if pos else None}


def coletar(sessao, nome, link):
    SAIDA.mkdir(parents=True, exist_ok=True)
    jid = link.rstrip("/").split("/")[-1]
    partes = []
    for ano in (CHEGADA.year - 2, CHEGADA.year - 1):                      # 2025 e 2026
        epoca = ano - 1871
        arq = SAIDA / f"{jid}_{epoca}.csv"
        if not arq.exists():
            r = sessao.get(f"{link}/jogos?epoca_id={epoca}", timeout=40)
            time.sleep(og.ESPERA)
            if "cloudflare" in r.text[:3000].lower() and "Jogos Realizados" not in r.text[:3000]:
                raise SystemExit("Cloudflare pediu verificação: parando para não insistir.")
            df, res = og.ler_pagina(r.text, nome, link, epoca)
            if df is None:
                print(f"  {nome} {ano}: {res}")
                continue
            df.to_csv(arq, index=False)
            print(f"  {nome} {ano}: {len(df)} linhas | {'ok' if res['ok'] else 'DIVERGE ' + str(res)}")
        partes.append(pd.read_csv(arq))
    return pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()


def medianas():
    """Medianas de Sucesso, Meio-termo e Fracasso nas contratações da gestão (mesmos números do retrato)."""
    d, nomes, ok = ri.classificar(ri.carregar())
    res = ri.resumo(d, nomes).set_index("Grupo")
    return res, ok


def main():
    alvos = pd.read_csv(PASTA / "dados" / "manuais" / "alvos_futuros.csv", sep=";")
    sessao = requests.Session()
    sessao.headers.update(og.HEADERS)
    ref, ver_ok = medianas()
    linhas, comp = [], []
    for a in alvos.to_dict("records"):
        print(a["Jogador"])
        p = perfil(sessao, a["ogol"])
        jogos = coletar(sessao, a["Jogador"], a["ogol"])
        if not jogos.empty:
            jogos["data"] = pd.to_datetime(jogos["data"])
            jogos = jogos[(jogos.data >= CHEGADA - pd.DateOffset(years=2)) & (jogos.data < CHEGADA)]
        usados = jogos[~jogos.nao_utilizado.astype(bool)] if len(jogos) else jogos
        minutos = int(usados.minutos.sum()) if len(usados) else 0
        adulto = usados[~usados.competicao.isin(["S20", "S17", "CSP", "AMI"])] if len(usados) else usados     # fora de base e amistosos
        min_adulto = int(adulto.minutos.sum()) if len(adulto) else 0
        nota = usados.nota.mean() if len(usados) and usados.nota.notna().any() else None
        idade = (CHEGADA - p["nascimento"]).days / 365.25 if p["nascimento"] is not None else None
        brasileiro = None if p["nacionalidade"] is None else p["nacionalidade"].startswith("Brasil")
        tipo = str(a["Tipo de negócio"])
        compra = None if tipo.strip().lower() in ("a definir", "", "nan") else (tipo.strip().lower() == "compra")
        crit = {"Compra paga": compra, "Idade até 24 anos na chegada": None if idade is None else idade <= 24, "Brasileiro": brasileiro}
        cumpre = sum(1 for v in crit.values() if v is True)
        sem_info = [k for k, v in crit.items() if v is None]
        linhas.append({
            "Jogador": a["Jogador"], "Posição": a["Posição"], "Clube atual": a["Clube atual"], "Idade na chegada prevista": round(idade, 1) if idade else None,
            "Nacionalidade": p["nacionalidade"], "Tipo de negócio": tipo, "Valor (M €)": a["Valor (M €)"], "Estágio": a["Estágio"],
            "Critério: compra paga": {True: "Sim", False: "Não", None: "Sem informação"}[crit["Compra paga"]],
            "Critério: idade até 24": {True: "Sim", False: "Não", None: "Sem informação"}[crit["Idade até 24 anos na chegada"]],
            "Critério: brasileiro": {True: "Sim", False: "Não", None: "Sem informação"}[crit["Brasileiro"]],
            "Critérios cumpridos (de 3)": cumpre, "Critérios sem informação": ", ".join(sem_info) or "-",
            "Antes: jogos (2 anos)": len(usados), "Antes: minutos": minutos,
            "Antes: jogos fora da base e de amistosos": len(adulto), "Antes: minutos fora da base e de amistosos": min_adulto,
            "Antes: minutos na base (sub-20, sub-17, Copinha)": minutos - min_adulto - int(usados[usados.competicao == "AMI"].minutos.sum()) if len(usados) else 0, "Antes: nota média": nota,
            "Antes: gols por 90": (usados.gols.sum() / minutos * 90) if minutos else None,
            "Antes: % titular": usados.titular.mean() if len(usados) else None,
            "Competições no período": ", ".join(sorted(usados.competicao.unique())) if len(usados) else "-",
            "Fonte": a["Fonte"], "Observação": a["Observação"],
        })
        for g in ref.index:
            comp.append({"Jogador": a["Jogador"], "Comparado com": g, "Jogadores no grupo": int(ref.loc[g, "Jogadores"]),
                         "Minutos antes: alvo": minutos, "Minutos antes fora da base: alvo": min_adulto, "Minutos antes: mediana do grupo": ref.loc[g, "Minutos nos 2 anos antes (mediana)"],
                         "Nota antes: alvo": nota, "Nota antes: mediana do grupo": ref.loc[g, "Nota média antes (mediana)"],
                         "Idade na chegada: alvo": round(idade, 1) if idade else None,
                         "Idade na chegada: mediana do grupo": ref.loc[g, "Idade na chegada (mediana)"]})
    out = pd.DataFrame(linhas)
    cmp_ = pd.DataFrame(comp)
    escrever(out, cmp_, ver_ok)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 40)
    print(out.drop(columns=["Fonte", "Observação", "Estágio"]).T.to_string())
    print(cmp_.round(2).to_string(index=False))


def escrever(out, cmp_, ver_ok):
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    leia = pd.DataFrame({"Leia primeiro": [
        "Alvos futuros do Cruzeiro (janela de 2027), pontuados com o retrato do jogador ideal. Gerado em 17/12/2026 por scripts/avaliar_alvos.py.",
        "Quem entra aqui: só nomes que a imprensa citou como alvo (Itatiaia e Central da Toca, 15 e 16/12/2026). Nenhum foi confirmado: as notícias falam em estudo e proposta recusada. Para incluir outro nome, acrescente uma linha em dados/manuais/alvos_futuros.csv.",
        "Os 3 critérios do retrato (vieram dos 5 Sucessos do Felipe): compra paga, idade até 24 anos na chegada e brasileiro. O tipo de negócio ainda não foi definido nas notícias; fica como 'Sem informação' e não conta nem a favor nem contra.",
        "Idade: calculada para 04/01/2027 (abertura da janela da CBF), com a data de nascimento do ogol.",
        "Métricas 'Antes': jogos, minutos e nota do ogol de 04/01/2025 a 31/12/2026, em qualquer clube, calculadas como nas contratações da gestão (todas as competições, inclusive amistosos e base). Não misturar ligas sem pensar: a nota do ogol em Série B ou estadual não equivale à da Série A. Por isso há colunas extras com os minutos fora da base e de amistosos: para quem joga muito no sub-20 (caso do Lorenzo), o total engana.",
        "Comparação com o retrato: a aba 'Comparação' coloca o alvo ao lado da mediana de Sucesso, Meio-termo e Fracasso (minutos antes, nota antes e idade). É uma régua, não uma nota.",
        "Limites: amostra de 25 jogadores comparáveis e 5 sucessos; as regras vieram dos mesmos jogadores que descrevem. Comprado e jovem deu certo em 4 de 9 casos. O retrato não mede encaixe tático nem posição: para laterais e zagueiros a comparação é mais fraca, porque os 5 Sucessos incluem 1 zagueiro e nenhum lateral.",
        "Não entram aqui: lesões, personalidade e adaptação ao modelo de Artur Jorge, que a diretoria cita como critério (NSC Total, 15/11/2026). Entram só como observação do Felipe, depois.",
    ]})
    cab = PatternFill("solid", fgColor="1F3B6E")
    with pd.ExcelWriter(R / "alvos_futuros.xlsx", engine="openpyxl") as xw:
        leia.to_excel(xw, sheet_name="Leia primeiro", index=False)
        out.to_excel(xw, sheet_name="Alvos", index=False)
        cmp_.to_excel(xw, sheet_name="Comparação", index=False)
        wb = xw.book
        for ws in wb.worksheets:
            if ws.title == "Leia primeiro":
                ws.column_dimensions["A"].width = 150
                for row in ws.iter_rows(min_row=2):
                    row[0].alignment = Alignment(wrap_text=True, vertical="top")
                continue
            for i, c in enumerate(ws[1], 1):
                c.font = Font(bold=True, color="FFFFFF")
                c.fill = cab
                c.alignment = Alignment(wrap_text=True, vertical="center")
                ws.column_dimensions[get_column_letter(i)].width = 18
                if "% " in str(c.value) or str(c.value).startswith("%"):
                    for cel in ws[get_column_letter(i)][1:]:
                        cel.number_format = "0%"
                if "nota" in str(c.value).lower() or "gols por 90" in str(c.value).lower():
                    for cel in ws[get_column_letter(i)][1:]:
                        cel.number_format = "0.00"
            ws.row_dimensions[1].height = 48
            ws.freeze_panes = "B2"
        wa = wb["Alvos"]
        for col in ("Estágio", "Fonte", "Observação"):
            idx = [c.value for c in wa[1]].index(col) + 1
            wa.column_dimensions[get_column_letter(idx)].width = 55
            for cel in wa[get_column_letter(idx)][1:]:
                cel.alignment = Alignment(wrap_text=True, vertical="top")


if __name__ == "__main__":
    main()
