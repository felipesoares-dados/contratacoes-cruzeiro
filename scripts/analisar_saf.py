"""Contexto da SAF: dinheiro, gasto com compras e desempenho do time, cruzados com as contratações e o veredito do Felipe.

Entradas: dados/manuais/saf_financeiro.csv, dados/manuais/saf_compras_2024.csv (balanço de 2024 via Itatiaia),
          relatorios/contratacoes_cruzeiro_pedrinho.xlsx (veredito), relatorios/metricas_jogadores.csv (valor pago e resultado),
          dados/brutos/ogol_jogos_cruzeiro.csv e ogol_tecnicos_jogos.csv (desempenho do time)
Saídas:   relatorios/saf_contexto.xlsx (+ csv de apoio)

Os números do balanço vêm de reportagens (o balanço oficial não foi lido); cada linha diz a fonte e o tipo (balanço, declaração, estimativa).
"""
from pathlib import Path

import openpyxl
import pandas as pd

PASTA = Path(__file__).resolve().parent.parent
R = PASTA / "relatorios"
M = PASTA / "dados" / "manuais"
VER = ["Sucesso", "Meio-termo", "Fracasso", "Ainda cedo"]
PTS = {"V": 3, "E": 1, "D": 0}


def ler(nome):
    return pd.read_csv(M / nome, sep=";", encoding="utf-8-sig")


def main():
    fin = ler("saf_financeiro.csv")
    fin["Valor (R$ mi)"] = pd.to_numeric(fin["Valor (R$ mi)"].astype("string").str.replace(",", "."), errors="coerce")
    c24 = ler("saf_compras_2024.csv")
    ws = openpyxl.load_workbook(R / "contratacoes_cruzeiro_pedrinho.xlsx")["Gestão Pedrinho"]
    cab = [c.value for c in ws[1]]
    lista = pd.DataFrame([[c.value for c in r] for r in ws.iter_rows(min_row=2) if r[0].value], columns=cab)
    lista["Chegada"] = pd.to_datetime(lista["Chegada"])
    met = pd.read_csv(R / "metricas_jogadores.csv", sep=";", decimal=",", encoding="utf-8-sig")
    col_res = [c for c in met.columns if c.startswith("Resultado financeiro")][0]
    lista = lista.merge(met[["Jogador", col_res]], on="Jogador", how="left")
    lista["Ano"] = lista.Chegada.dt.year

    # 1) saldo a pagar por compra de direitos (nota 16 do balanço) x veredito
    for c in ("Saldo a pagar em 31/12/2024 (R$ mi)", "Saldo a pagar em 31/12/2025 (R$ mi)"):
        c24[c] = c24[c].astype(str).str.replace(",", ".").astype(float)
    sal = c24.groupby("Jogador")[["Saldo a pagar em 31/12/2024 (R$ mi)", "Saldo a pagar em 31/12/2025 (R$ mi)"]].sum().reset_index()
    cruz = lista.merge(sal, on="Jogador", how="left")
    cruz[["Saldo a pagar em 31/12/2024 (R$ mi)", "Saldo a pagar em 31/12/2025 (R$ mi)"]] = cruz[["Saldo a pagar em 31/12/2024 (R$ mi)", "Saldo a pagar em 31/12/2025 (R$ mi)"]].fillna(0.0)
    cruz["Tem saldo no balanço"] = (cruz["Saldo a pagar em 31/12/2024 (R$ mi)"] + cruz["Saldo a pagar em 31/12/2025 (R$ mi)"]) > 0
    t1 = cruz[cruz["Tem saldo no balanço"]][["Jogador", "Seu veredito", "Chegada", "Saldo a pagar em 31/12/2024 (R$ mi)", "Saldo a pagar em 31/12/2025 (R$ mi)", "Valor pago (M €)"]].sort_values("Saldo a pagar em 31/12/2025 (R$ mi)", ascending=False)
    gg = cruz.groupby("Seu veredito")
    tot1 = pd.DataFrame({"Jogadores da lista": gg.size(), "Com saldo no balanço": gg["Tem saldo no balanço"].sum(),
                         "Saldo a pagar em 31/12/2024 (R$ mi)": gg["Saldo a pagar em 31/12/2024 (R$ mi)"].sum(),
                         "Saldo a pagar em 31/12/2025 (R$ mi)": gg["Saldo a pagar em 31/12/2025 (R$ mi)"].sum()}).reindex(VER).reset_index().rename(columns={"Seu veredito": "Veredito"})
    tot1["% do saldo de 2025"] = tot1["Saldo a pagar em 31/12/2025 (R$ mi)"] / tot1["Saldo a pagar em 31/12/2025 (R$ mi)"].sum()

    # 2) valor pago (ogol) e resultado por veredito
    g = lista.groupby("Seu veredito")
    t2 = pd.DataFrame({
        "Jogadores": g.size(), "Com valor pago conhecido": g["Valor pago (M €)"].count(),
        "Valor pago somado (M €)": g["Valor pago (M €)"].sum(), "Valor pago mediano (M €)": g["Valor pago (M €)"].median(),
        "Com resultado financeiro": g[col_res].count(), "Resultado financeiro somado (M €)": g[col_res].sum(),
    }).reindex(VER).reset_index().rename(columns={"Seu veredito": "Veredito"})
    t2["% do valor pago conhecido"] = t2["Valor pago somado (M €)"] / t2["Valor pago somado (M €)"].sum()

    # 3) ano a ano: contratações + contexto financeiro
    anos = []
    for a in (2024, 2025, 2026):
        x = lista[lista.Ano == a]
        lin = {"Ano da chegada": a, "Contratações": len(x), "Com valor pago conhecido": int(x["Valor pago (M €)"].notna().sum()),
               "Valor pago somado (M €)": x["Valor pago (M €)"].sum()}
        for v in VER:
            lin[v] = int((x["Seu veredito"] == v).sum())
        anos.append(lin)
    t3 = pd.DataFrame(anos)
    ctx = fin.copy()
    ctx["Ano"] = ctx.Ano.astype(int)
    for ind, nome in (("Receita operacional líquida", "Receita líquida (R$ mi)"), ("Prejuízo do exercício", "Prejuízo (R$ mi)"),
                      ("Aquisições de intangível – atletas (investimento)", "Aquisições de atletas (R$ mi)"),
                      ("Folha: salários, direito de imagem, encargos e benefícios", "Folha do ano (R$ mi)"),
                      ("Aportes do controlador (AFAC + empréstimo)", "Aportes (R$ mi)"), ("Passivo total (dívida bruta)", "Passivo total (R$ mi)")):
        m = ctx[ctx.Indicador == ind].set_index("Ano")["Valor (R$ mi)"]
        t3[nome] = t3["Ano da chegada"].map(m)

    # 4) desempenho do time por ano e por técnico
    tm = pd.read_csv(PASTA / "dados" / "brutos" / "ogol_jogos_cruzeiro.csv")
    tec = pd.read_csv(PASTA / "dados" / "brutos" / "ogol_tecnicos_jogos.csv")[["data", "tecnico"]].drop_duplicates("data")
    tm = tm.merge(tec, on="data", how="left")
    tm["data"] = pd.to_datetime(tm.data)
    tm = tm[tm.data >= "2024-04-29"].copy()
    tm["pts"] = tm.resultado.map(PTS)
    tm["Ano"] = tm.data.dt.year

    def resumo(df, chave):
        s = df.groupby(chave).agg(Jogos=("pts", "size"), Vitórias=("resultado", lambda r: (r == "V").sum()), Empates=("resultado", lambda r: (r == "E").sum()),
                                  Derrotas=("resultado", lambda r: (r == "D").sum()), Pontos=("pts", "sum")).reset_index()
        s["Aproveitamento"] = s.Pontos / (s.Jogos * 3)
        return s
    t4 = resumo(tm, "Ano")
    t4b = resumo(tm[tm.competicao.str.startswith("Brasileirão")], "Ano").rename(columns={"Ano": "Ano (Brasileirão)"})
    t5 = resumo(tm, "tecnico").rename(columns={"tecnico": "Técnico"})

    escrever(fin, t1, tot1, t2, t3, t4, t4b, t5)
    for n, t in (("saf_saldo_a_pagar_x_veredito", t1), ("saf_valor_por_veredito", t2), ("saf_ano_a_ano", t3)):
        t.to_csv(R / f"{n}.csv", sep=";", index=False, encoding="utf-8-sig", decimal=",")
    pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30)
    print(t1.drop(columns="Chegada").round(2).to_string(index=False)); print(tot1.round(3).to_string(index=False)); print(t2.round(2).to_string(index=False))
    print(t3.round(1).to_string(index=False)); print(t4.round(3).to_string(index=False)); print(t4b.round(3).to_string(index=False))


def escrever(fin, t1, tot1, t2, t3, t4, t4b, t5):
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    leia = pd.DataFrame({"Leia primeiro": [
        "Contexto da SAF do Cruzeiro para o modelo de contratações. Dados de 17/12/2026; valores em R$ milhões, salvo onde diz M € (milhões de euros).",
        "Os números de 2023 a 2025 vêm das demonstrações financeiras do Cruzeiro SAF (PDFs publicados no Diário do Comércio, lidos). 2026 ainda não tem balanço: o que há é estimativa de reportagem. A coluna 'Tipo de fonte' diz se o número é do balanço, declaração de dirigente ou estimativa.",
        "Dívida = passivo total do balanço (1.363,7 em 2025 e 1.310,7 em 2024, reapresentado). Os auditores deram opinião com ressalva nos dois anos: a SAF não testou a recuperabilidade do ágio de R$ 561,9 mi, e há diferença de R$ 96,2 mi nas contas com a Associação.",
        "Saldo a pagar (nota 16 do balanço): é o que a SAF ainda devia por compra de direitos de cada atleta em 31/12. Não é o preço pago nem o gasto do ano (a Itatiaia chamou o saldo de 2024 de 'compras de 2024', o que está errado). O gasto do ano com atletas é a linha Aquisições de intangível: 331,9 em 2024 e 364,0 em 2025.",
        "Poucos pontos: 3 anos de balanço e 34 contratações. O contexto financeiro ajuda a ler as janelas, não a prever quem dá certo.",
        "Desempenho do time: jogos do Cruzeiro desde 29/04/2024 em todas as competições (ogol). Aproveitamento = pontos / pontos possíveis.",
    ]})
    caminho = R / "saf_contexto.xlsx"
    cab = PatternFill("solid", fgColor="1F3B6E")
    with pd.ExcelWriter(caminho, engine="openpyxl") as xw:
        leia.to_excel(xw, sheet_name="Leia primeiro", index=False)
        fin.to_excel(xw, sheet_name="Finanças da SAF", index=False)
        t3.to_excel(xw, sheet_name="Ano a ano", index=False)
        t1.to_excel(xw, sheet_name="Saldo a pagar x veredito", index=False)
        tot1.to_excel(xw, sheet_name="Saldo a pagar x veredito", index=False, startrow=len(t1) + 3)
        t2.to_excel(xw, sheet_name="Valor pago por veredito", index=False)
        t4.to_excel(xw, sheet_name="Time por ano e técnico", index=False)
        t4b.to_excel(xw, sheet_name="Time por ano e técnico", index=False, startrow=len(t4) + 3)
        t5.to_excel(xw, sheet_name="Time por ano e técnico", index=False, startrow=len(t4) + len(t4b) + 6)
        wb = xw.book
        for w in wb.worksheets:
            if w.title == "Leia primeiro":
                w.column_dimensions["A"].width = 150
                for row in w.iter_rows(min_row=2):
                    row[0].alignment = Alignment(wrap_text=True, vertical="top")
                continue
            for i in range(1, w.max_column + 1):
                w.column_dimensions[get_column_letter(i)].width = 18
            for c in w[1]:
                c.font = Font(bold=True, color="FFFFFF"); c.fill = cab; c.alignment = Alignment(wrap_text=True, vertical="center")
            w.row_dimensions[1].height = 45
        wb["Finanças da SAF"].column_dimensions["B"].width = 38
        wb["Finanças da SAF"].column_dimensions["D"].width = 60
        wb["Finanças da SAF"].column_dimensions["F"].width = 70
        wb["Time por ano e técnico"].column_dimensions["A"].width = 24
        # percentuais
        for w in wb.worksheets:
            heads = {}
            for row in w.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and (c.value.startswith("%") or c.value == "Aproveitamento"):
                        heads[c.column] = c.row
                    elif c.column in heads and c.row > heads[c.column] and isinstance(c.value, (int, float)):
                        c.number_format = "0%"


if __name__ == "__main__":
    main()
