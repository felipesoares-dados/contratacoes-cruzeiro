"""Estilo dos laterais do Artur Jorge a partir dos prints "Resumo do jogador" do Simonetti Stats (transcritos pelo Felipe).

Entrada: dados/manuais/simonetti_resumo_jogador.csv (15 indicadores por 90 min, ranking e percentil entre os laterais do campeonato).
Saída: relatorios/estilo_laterais_artur.xlsx com percentis por jogador, média por bloco (Ataque, Criação e posse, Defesa e duelos),
e o padrão do grupo (mediana, mínimo e máximo do percentil; quantos jogadores ficam em P70 ou mais / P30 ou menos em cada indicador).
Limites: poucos jogadores (2 a 4 por lado); percentil é dentro do campeonato e da posição (Brasileirão, Liga Portugal), não entre ligas;
os números são da temporada inteira do jogador, não só do período dele com o Artur Jorge; mede o TIPO de jogador, não a ordem do técnico.
"""
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

PASTA = Path(__file__).resolve().parent.parent
CSV = PASTA / "dados" / "manuais" / "simonetti_resumo_jogador.csv"
SAIDA = PASTA / "relatorios" / "estilo_laterais_artur.xlsx"
ALTO, BAIXO = 70, 30
ALVOS = {("Vitinho", 27), ("Lorenzo Silva Martins", 19)}      # (jogador, idade no print): o resto é referência do Artur Jorge


def carregar(prefixo="Lateral"):
    d = pd.read_csv(CSV, sep=";")
    d = d[d["Posição"].str.startswith(prefixo)].copy()
    d["Percentil"] = pd.to_numeric(d["Percentil"], errors="coerce")
    d["Rótulo"] = d["Jogador"] + " (" + d["Clube"] + ", " + d["Idade"].astype(str) + " anos)"
    d["Papel"] = ["Alvo" if (j, i) in ALVOS else "Referência Artur" for j, i in zip(d.Jogador, d.Idade)]
    return d


def tabelas(d):
    ordem = list(dict.fromkeys(d["Indicador"]))
    cab = d.drop_duplicates("Rótulo").set_index("Rótulo")[["Papel", "Posição", "Competição", "Minutos (print)", "Overall"]]
    perc = d.pivot(index="Rótulo", columns="Indicador", values="Percentil")[ordem]
    por90 = d.pivot(index="Rótulo", columns="Indicador", values="Por 90")[ordem]
    blocos = d.groupby(["Rótulo", "Bloco"]).Percentil.mean().round(0).unstack()[["Ataque", "Criação e posse", "Defesa e duelos"]]
    return ordem, cab, perc, por90, blocos


def padrao(d, ordem):
    linhas = []
    d = d[d.Papel == "Referência Artur"]
    for lado, g in [("Todos", d), ("Lateral direito", d[d.Posição == "Lateral direito"]), ("Lateral esquerdo", d[d.Posição == "Lateral esquerdo"])]:
        for ind in ordem:
            p = g[g.Indicador == ind].Percentil.dropna()
            if p.empty:
                continue
            linhas.append({"Grupo": lado, "Indicador": ind, "Bloco": g[g.Indicador == ind].Bloco.iloc[0], "Jogadores com dado": len(p),
                           "Percentil mediano": p.median(), "Mín": p.min(), "Máx": p.max(),
                           f"Em P{ALTO} ou mais": int((p >= ALTO).sum()), f"Em P{BAIXO} ou menos": int((p <= BAIXO).sum())})
    return pd.DataFrame(linhas)


def alvos_vs_artur(d, ordem):
    """Cada alvo contra os laterais do Artur do mesmo lado, em valores por 90 min (comparável entre ligas melhor que o percentil, que depende do grupo do campeonato)."""
    linhas = []
    for (j, i) in sorted(ALVOS):
        a = d[(d.Jogador == j) & (d.Idade == i)]
        if a.empty:
            continue
        lado = a.Posição.iloc[0]
        ref = d[(d.Papel == "Referência Artur") & (d.Posição == lado)]
        for ind in ordem:
            r = ref[ref.Indicador == ind]["Por 90"]
            x = a[a.Indicador == ind].iloc[0]
            if r.empty:
                continue
            pos = "dentro da faixa" if r.min() <= x["Por 90"] <= r.max() else ("acima da faixa" if x["Por 90"] > r.max() else "abaixo da faixa")
            linhas.append({"Alvo": j, "Lado": lado, "Bloco": x["Bloco"], "Indicador": ind, "Por 90 do alvo": x["Por 90"],
                           "Laterais do Artur (mediana)": round(r.median(), 2), "Mín": r.min(), "Máx": r.max(), "Nº de referências": len(r),
                           "Alvo na faixa": pos, "Percentil do alvo no campeonato dele": x["Percentil"], "Jogadores no grupo do percentil": x["Total na posição"]})
    df = pd.DataFrame(linhas)
    resumo = df.groupby(["Alvo", "Bloco"])["Alvo na faixa"].value_counts().unstack(fill_value=0).reset_index() if not df.empty else df
    return df, resumo


def formatar(path):
    wb = load_workbook(path)
    verde, verm = PatternFill("solid", fgColor="C6EFCE"), PatternFill("solid", fgColor="F8CBAD")
    for ws in wb.worksheets:
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F3864")
            c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.freeze_panes = "B2" if ws.title in ("Percentis", "Por 90", "Blocos") else "A2"
        for col in ws.columns:
            w = max(len(str(c.value)) if c.value is not None else 0 for c in col[:80])
            ws.column_dimensions[col[0].column_letter].width = min(max(10, w + 2), 48 if ws.title != "Leia primeiro" else 130)
        if ws.title in ("Percentis", "Blocos"):
            primeira = 7      # as 6 primeiras colunas são rótulo, papel, posição, competição, minutos e overall
            for row in ws.iter_rows(min_row=2, min_col=primeira):
                for c in row:
                    if isinstance(c.value, (int, float)):
                        if c.value >= ALTO:
                            c.fill = verde
                        elif c.value <= BAIXO:
                            c.fill = verm
    ws = wb["Leia primeiro"]
    for row in ws.iter_rows():
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(path)


def main():
    d = carregar()
    ordem, cab, perc, por90, blocos = tabelas(d)
    pad = padrao(d, ordem)
    av, avr = alvos_vs_artur(d, ordem)
    texto = [
        "ESTILO DOS LATERAIS DO ARTUR JORGE (Simonetti Stats, prints do Felipe) — descritivo",
        "",
        "O que é: percentil de cada indicador entre os laterais do campeonato (Brasileirão ou Liga Portugal). P100 = melhor da posição; P0 = pior. Verde = P70 ou mais; vermelho = P30 ou menos.",
        "Quem entra: laterais que o Artur Jorge usou (Botafogo 2024, Braga 2023/24, Cruzeiro 2026). Os números são da temporada inteira do jogador, não só do período dele com o Artur.",
        "Limites: 2 a 4 jogadores por lado; ligas diferentes; a temporada de cada print foi deduzida pela idade e pelos minutos do ogol (a coluna Observação do CSV guarda a dedução); o Simonetti conta ~8 a 12% a mais de minutos que o ogol.",
        "Não prova que o Artur 'pede' esse perfil: pode ser só o elenco que ele encontrou. Para saber se é pedido do técnico, falta ver o mesmo tipo de jogador em muitos times dele.",
        "Abas: Percentis, Por 90, Blocos (média dos percentis por bloco), Padrão (mediana, mínimo e máximo por indicador dos laterais do Artur), Alvos por 90 e Alvos resumo (Vitinho 2026 e Lorenzo contra os laterais dele do mesmo lado).",
        "Alvos: o percentil do Lorenzo é entre só 8 laterais da Série B e o do Vitinho entre 44 da Série A; por isso a comparação justa é pelo valor por 90 min contra a faixa (mín–máx) dos laterais do Artur. Série B e Série A têm ritmo diferente.",
    ]
    with pd.ExcelWriter(SAIDA, engine="openpyxl") as w:
        pd.DataFrame({"Leia primeiro": texto}).to_excel(w, sheet_name="Leia primeiro", index=False)
        cab.join(perc).reset_index().to_excel(w, sheet_name="Percentis", index=False)
        cab.join(por90).reset_index().to_excel(w, sheet_name="Por 90", index=False)
        cab.join(blocos).reset_index().to_excel(w, sheet_name="Blocos", index=False)
        pad.to_excel(w, sheet_name="Padrão", index=False)
        av.to_excel(w, sheet_name="Alvos por 90", index=False)
        avr.to_excel(w, sheet_name="Alvos resumo", index=False)
    formatar(SAIDA)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print(cab.join(blocos).to_string()); print(avr.to_string(index=False)); print(av[av["Alvo na faixa"] != "dentro da faixa"][["Alvo","Indicador","Por 90 do alvo","Mín","Máx","Alvo na faixa"]].to_string(index=False))
    print(pad[pad.Grupo == "Todos"].to_string(index=False))
    print(pad[pad.Grupo != "Todos"].query("`Percentil mediano` >= 70 or `Percentil mediano` <= 30").to_string(index=False))


if __name__ == "__main__":
    main()
