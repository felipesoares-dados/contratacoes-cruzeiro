"""Retrato do jogador ideal (contratações do Cruzeiro na gestão Pedrinho).

Compara o perfil de chegada (idade, origem, valor, experiência dos 2 anos anteriores) de quem deu certo com o de quem não deu.
Critério de "deu certo":
  - se o Felipe preencheu a coluna "Seu veredito" (10 ou mais jogadores) em relatorios/contratacoes_cruzeiro_pedrinho.xlsx, usa o veredito dele;
  - senão, usa um critério PROVISÓRIO: % dos minutos quando disponível (60% ou mais = Muito usado, 30% a 60% = Rodízio, menos de 30% = Pouco usado).
Quem chegou em "meio de 2026" fica fora (Ainda cedo). Mostra também as regras simples testadas e quantos critérios do retrato cada jogador cumpre.

Entradas: relatorios/metricas_jogadores.csv e relatorios/contratacoes_cruzeiro_pedrinho.xlsx
Saídas:   relatorios/retrato_ideal.xlsx e relatorios/retrato_ideal.md
"""
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

PASTA = Path(__file__).resolve().parent.parent
R = PASTA / "relatorios"
EXTERIOR = {"Juventus", "Independiente del Valle", "Udinese", "Sassuolo", "Cerro Porteño", "Arsenal", "Bournemouth", "Besiktas", "Millonarios",
            "Zenit", "LA Galaxy", "Racing Club", "Neom SC", "Al-Nassr", "Al-Ettifaq"}


def carregar():
    ws = openpyxl.load_workbook(R / "contratacoes_cruzeiro_pedrinho.xlsx")["Gestão Pedrinho"]
    cab = [c.value for c in ws[1]]
    lista = pd.DataFrame([[c.value for c in r] for r in ws.iter_rows(min_row=2) if r[0].value], columns=cab)
    m = pd.read_csv(R / "metricas_jogadores.csv", sep=";", decimal=",")
    d = lista[["Jogador", "Idade na chegada", "Nacionalidade", "Veio de", "Janela", "Seu veredito"]].merge(
        m.drop(columns=["Nº"], errors="ignore"), on="Jogador", how="left")
    d["Estrangeiro"] = ~d.Nacionalidade.str.startswith("Brasil")
    d["Veio do exterior"] = d["Veio de"].isin(EXTERIOR)
    d["Atacante"] = d.Grupo == "Atacante"
    return d


def classificar(d):
    ver = d["Seu veredito"].fillna("").astype(str).str.strip()
    ver_ok = ver.isin(["Sucesso", "Meio-termo", "Fracasso"]).sum() >= 10
    if ver_ok:
        d["Critério"] = "Veredito do Felipe"
        d["Grupo de sucesso"] = ver.where(ver.isin(["Sucesso", "Meio-termo", "Fracasso"]), "Ainda cedo")
        nomes = ("Sucesso", "Meio-termo", "Fracasso")
    else:
        u = d["% dos minutos quando disponível"]
        d["Critério"] = "Provisório (uso pelo técnico)"
        d["Grupo de sucesso"] = np.where(d.Janela == "meio de 2026", "Ainda cedo",
                                         np.where(u >= 0.60, "Muito usado", np.where(u >= 0.30, "Rodízio", "Pouco usado")))
        nomes = ("Muito usado", "Rodízio", "Pouco usado")
    return d, nomes, ver_ok


def resumo(d, nomes):
    linhas = []
    for nome in nomes:
        x = d[d["Grupo de sucesso"] == nome]
        troca = x["Sobrevive à troca de técnico"].isin(["Sim", "Não"])
        linhas.append({
            "Grupo": nome, "Jogadores": len(x),
            "Idade na chegada (mediana)": x["Idade na chegada"].median(),
            "% estrangeiros": x.Estrangeiro.mean(), "% vieram do exterior": x["Veio do exterior"].mean(),
            "% atacantes": x.Atacante.mean(), "% compra paga": (x.Tipo == "Compra").mean(),
            "Valor pago, mediana (M €)": x["Valor pago (M €)"].median(), "Com valor informado": int(x["Valor pago (M €)"].notna().sum()),
            "Jogos nos 2 anos antes (mediana)": x["Antes: jogos (2 anos)"].median(),
            "Minutos nos 2 anos antes (mediana)": x["Antes: minutos"].median(),
            "Nota média antes (mediana)": x["Antes: nota média"].median(),
            "Gols por 90 antes (mediana)": x["Antes: gols por 90"].median(),
            "% sobrevive à troca de técnico (dos que viveram troca)": (x.loc[troca, "Sobrevive à troca de técnico"] == "Sim").mean() if troca.any() else None,
            "Resultado financeiro, mediana (M €)": x["Resultado financeiro (M €)"].median(),
        })
    return pd.DataFrame(linhas)


REGRAS = [
    ("Brasileiro", lambda d: ~d.Estrangeiro),
    ("Idade de 22 a 30 anos na chegada", lambda d: d["Idade na chegada"].between(22, 30)),
    ("4.500 minutos ou mais nos 2 anos antes", lambda d: d["Antes: minutos"] >= 4500),
    ("8.000 minutos ou mais nos 2 anos antes", lambda d: d["Antes: minutos"] >= 8000),
    ("80 jogos ou mais nos 2 anos antes", lambda d: d["Antes: jogos (2 anos)"] >= 80),
    ("Nota média antes de 7,0 ou mais", lambda d: d["Antes: nota média"] >= 7.0),
    ("Compra paga (não empréstimo nem livre)", lambda d: d.Tipo == "Compra"),
    ("Não é atacante", lambda d: ~d.Atacante),
    ("Idade até 24 anos na chegada", lambda d: d["Idade na chegada"] <= 24),
    ("Compra paga + idade até 24 anos", lambda d: (d.Tipo == "Compra") & (d["Idade na chegada"] <= 24)),
    ("Brasileiro + 4.500 min antes + idade 22 a 30", lambda d: (~d.Estrangeiro) & (d["Antes: minutos"] >= 4500) & d["Idade na chegada"].between(22, 30)),
]
CRITERIOS_PROV = ["Brasileiro", "Idade de 22 a 30 anos na chegada", "4.500 minutos ou mais nos 2 anos antes"]
CRITERIOS_VER = ["Compra paga (não empréstimo nem livre)", "Idade até 24 anos na chegada", "Brasileiro"]


def testar_regras(d, topo, base):
    x = d[d["Grupo de sucesso"].isin([topo, base, "Rodízio", "Meio-termo"])]
    n_topo, n_base = (x["Grupo de sucesso"] == topo).sum(), (x["Grupo de sucesso"] == base).sum()
    linhas = []
    for nome, f in REGRAS:
        marc = f(x).fillna(False)
        a = int((marc & (x["Grupo de sucesso"] == topo)).sum())
        b = int((marc & (x["Grupo de sucesso"] == base)).sum())
        c = int(marc.sum())
        linhas.append({"Regra": nome, "Jogadores que cumprem": c, f"Desses, {topo}": a, f"Desses, {base}": b,
                       f"% {topo} entre quem cumpre": a / c if c else None, f"% {topo} entre quem não cumpre": (n_topo - a) / (len(x) - c) if len(x) - c else None,
                       f"% dos {topo} que cumprem": a / n_topo if n_topo else None, f"% dos {base} que cumprem": b / n_base if n_base else None})
    return pd.DataFrame(linhas), len(x), int(n_topo), int(n_base)


def aderencia(d, criterios):
    f = dict(REGRAS)
    d["Critérios do retrato cumpridos (de 3)"] = sum(f[c](d).fillna(False).astype(int) for c in criterios)
    return d


def main():
    d = carregar()
    d, nomes, ver_ok = classificar(d)
    d = aderencia(d, CRITERIOS_VER if ver_ok else CRITERIOS_PROV)
    topo, base = nomes[0], nomes[2]
    res = resumo(d, nomes)
    regras, n_x, n_topo, n_base = testar_regras(d, topo, base)
    cols = ["Grupo de sucesso", "Jogador", "Grupo", "Idade na chegada", "Nacionalidade", "Veio de", "Tipo", "Valor pago (M €)", "Janela", "Antes: jogos (2 anos)",
            "Antes: minutos", "Antes: nota média", "Antes: gols por 90", "% dos minutos quando disponível", "Papel quando disponível",
            "Sobrevive à troca de técnico", "Resultado financeiro (M €)", "Critérios do retrato cumpridos (de 3)"]
    jog = d[cols].copy()
    jog["ordem"] = jog["Grupo de sucesso"].map({n: i for i, n in enumerate(list(nomes) + ["Ainda cedo"])})
    jog = jog.sort_values(["ordem", "% dos minutos quando disponível"], ascending=[True, False]).drop(columns="ordem")
    escrever(jog, res, regras, d, nomes, ver_ok, n_x, n_topo, n_base)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print(res.round(2).T.to_string())
    print(regras.round(2).to_string(index=False))
    print(jog.groupby(["Grupo de sucesso", "Critérios do retrato cumpridos (de 3)"]).size().unstack(fill_value=0))
    print(jog[jog["Grupo de sucesso"] == "Ainda cedo"][["Jogador", "Critérios do retrato cumpridos (de 3)"]].to_string(index=False))


def escrever(jog, res, regras, d, nomes, ver_ok, n_x, n_topo, n_base):
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    topo = nomes[0]
    leia = pd.DataFrame({"Leia primeiro": [
        "Retrato do jogador ideal: o que quem deu certo tinha na chegada, comparado com quem não deu. Contratações do Cruzeiro desde 29/04/2024 (dados do ogol.com.br, 17/12/2026).",
        ("Critério de sucesso: o veredito preenchido pelo Felipe." if ver_ok else
         "Critério de sucesso PROVISÓRIO: % dos minutos quando disponível (lesões declaradas saem da conta). 60% ou mais = Muito usado, 30% a 60% = Rodízio, menos de 30% = Pouco usado. Quando o Felipe preencher o 'Seu veredito', o script usa o dele."),
        "Ainda cedo: quem chegou em meio de 2026 (7 jogadores) fica fora das comparações. Eles aparecem na aba Jogadores com a quantidade de critérios do retrato que cumprem.",
        f"Amostra pequena ({n_x} jogadores comparáveis, {n_topo} no grupo de cima): é um retrato descritivo, não uma previsão. As regras testadas usam os mesmos jogadores que as originaram, então valem como pista, não como prova.",
        "Valor pago só existe para as compras com preço informado. Empréstimos e contratações livres ficam sem valor.",
        "Nota e minutos 'antes' são dos 2 anos anteriores à chegada, em qualquer clube, no ogol. Misturam nível de campeonato, então comparam jogadores de ligas diferentes de forma aproximada.",
        "Leia a aba 'Regras testadas' com cuidado: ela mostra quantos jogadores cumprem cada regra e quantos deles deram certo, inclusive os que não deram.",
    ]})
    caminho = R / "retrato_ideal.xlsx"
    cab = PatternFill("solid", fgColor="1F3B6E")
    with pd.ExcelWriter(caminho, engine="openpyxl") as xw:
        leia.to_excel(xw, sheet_name="Leia primeiro", index=False)
        res.to_excel(xw, sheet_name="Perfil por grupo", index=False)
        regras.to_excel(xw, sheet_name="Regras testadas", index=False)
        jog.to_excel(xw, sheet_name="Jogadores", index=False)
        wb = xw.book
        for ws in wb.worksheets:
            for i, c in enumerate(ws[1], 1):
                if ws.title != "Leia primeiro":
                    c.font = Font(bold=True, color="FFFFFF")
                    c.fill = cab
                    c.alignment = Alignment(wrap_text=True, vertical="center")
                    ws.column_dimensions[get_column_letter(i)].width = 30 if i == 1 and ws.title != "Jogadores" else 15
                    if str(c.value).startswith("%"):
                        for cel in ws[get_column_letter(i)][1:]:
                            cel.number_format = "0%"
            if ws.title != "Leia primeiro":
                ws.row_dimensions[1].height = 62
                ws.freeze_panes = "B2"
        wb["Jogadores"].column_dimensions["B"].width = 20
        wb["Regras testadas"].column_dimensions["A"].width = 46
        wl = wb["Leia primeiro"]
        wl.column_dimensions["A"].width = 150
        for row in wl.iter_rows(min_row=2):
            row[0].alignment = Alignment(wrap_text=True, vertical="top")


if __name__ == "__main__":
    main()
