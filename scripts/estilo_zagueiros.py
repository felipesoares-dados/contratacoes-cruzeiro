"""Estilo dos zagueiros do Artur Jorge a partir dos prints "Resumo do jogador" do Simonetti Stats (transcritos pelo Felipe).

Entrada: dados/manuais/simonetti_resumo_jogador.csv (linhas com Posição "Zagueiro...").
Saída: relatorios/estilo_zagueiros_artur.xlsx com percentis, valores por 90 min, média por bloco, padrão do grupo
(mediana, mínimo e máximo; quantos em P70 ou mais / P30 ou menos) e comparação Cruzeiro 2026 x Botafogo 2024 x Braga.
Limites: 8 zagueiros de referência em 3 clubes e 2 campeonatos; percentil é dentro do campeonato e da posição (48 a 54 zagueiros),
não entre ligas; números da temporada inteira do jogador, não só do período com o Artur; mede o TIPO de jogador, não a ordem do técnico.
José Fonte (print do Casa Pia, 41 anos) não é do período do Artur e fica fora da faixa.
"""
from pathlib import Path

import pandas as pd

from estilo_laterais import ALTO, BAIXO, carregar, formatar, tabelas

PASTA = Path(__file__).resolve().parent.parent
SAIDA = PASTA / "relatorios" / "estilo_zagueiros_artur.xlsx"
FORA = {("José Fonte", 41)}          # print fora do período do Artur: aparece nas abas, mas não entra na faixa


def preparar():
    d = carregar("Zagueiro")
    d["Papel"] = ["Fora do período do Artur" if (j, i) in FORA else "Referência Artur" for j, i in zip(d.Jogador, d.Idade)]
    d["Time-temporada"] = d["Clube"].replace({"SAF Botafogo": "Botafogo 2024", "Cruzeiro": "Cruzeiro 2026", "Sporting Braga": "Braga 2023/24"})
    return d


def padrao(d, ordem):
    d = d[d.Papel == "Referência Artur"]
    linhas = []
    for nome, g in [("Todos", d), ("Zagueiro direito", d[d.Posição == "Zagueiro direito"]), ("Zagueiro esquerdo", d[d.Posição == "Zagueiro esquerdo"])]:
        for ind in ordem:
            s = g[g.Indicador == ind]
            p, v = s.Percentil.dropna(), s["Por 90"]
            if v.empty:
                continue
            linhas.append({"Grupo": nome, "Indicador": ind, "Bloco": s.Bloco.iloc[0], "Jogadores": len(v), "Com percentil": len(p),
                           "Por 90 mediano": round(v.median(), 2), "Por 90 mín": v.min(), "Por 90 máx": v.max(),
                           "Percentil mediano": p.median() if len(p) else None, "Percentil mín": p.min() if len(p) else None,
                           "Percentil máx": p.max() if len(p) else None,
                           f"Em P60 ou mais": int((p >= 60).sum()), f"Em P{ALTO} ou mais": int((p >= ALTO).sum()), f"Em P{BAIXO} ou menos": int((p <= BAIXO).sum())})
    return pd.DataFrame(linhas)


def por_clube(d):
    """Mediana do percentil por bloco em cada time-temporada: mostra se o perfil se repete entre os clubes dele."""
    r = d[d.Papel == "Referência Artur"]
    t = r.groupby(["Time-temporada", "Jogador", "Bloco"]).Percentil.mean().groupby(["Time-temporada", "Bloco"]).median().unstack().round(0)
    t["Jogadores"] = r.drop_duplicates(["Jogador", "Idade"]).groupby("Time-temporada").size()
    return t[["Jogadores", "Ataque", "Criação e posse", "Defesa e duelos"]].reset_index()


def main():
    d = preparar()
    ordem, cab, perc, por90, blocos = tabelas(d)
    pad = padrao(d, ordem)
    clube = por_clube(d)
    texto = [
        "ESTILO DOS ZAGUEIROS DO ARTUR JORGE (Simonetti Stats, prints do Felipe) — descritivo",
        "",
        "O que é: percentil de cada indicador entre os zagueiros do campeonato (Brasileirão ou Liga Portugal). P100 = melhor da posição; P0 = pior. Verde = P70 ou mais; vermelho = P30 ou menos.",
        "Quem entra: Cruzeiro 2026 (Fabrício Bruno, Jonathan Jesus, João Marcelo, Villalba), Botafogo 2024 (Barboza, Bastos) e Braga (Niakaté e José Fonte). O José Fonte do Casa Pia (41 anos) é de outro período e fica de fora da faixa.",
        "Limites: 8 zagueiros de referência; 2 campeonatos; temporada de cada print deduzida pela idade e pelos minutos do ogol (coluna Observação do CSV guarda a dedução); o Simonetti conta ~8 a 20% a mais de minutos que o ogol.",
        "Percentil em branco = o jogador ficou em zero no indicador (o print traz traço); 'Com percentil' conta só os que têm valor, então a mediana do percentil de gols, assistências e passes decisivos vem de poucos jogadores: para esses, use o Por 90 mediano.",
        "Braga tem 2 zagueiros (Niakaté e Fonte); o Fonte do Braga é de 2022/23 ou 2023/24 (ogol só mostra 2023/24) - a confirmar.",
        "Não prova que o Artur 'pede' esse perfil: pode ser só o elenco que ele encontrou.",
        "Abas: Percentis, Por 90, Blocos (média dos percentis por bloco), Padrão (por 90 e percentil: mediana, mín e máx dos zagueiros do Artur), Por clube (mediana por bloco em cada time-temporada).",
    ]
    with pd.ExcelWriter(SAIDA, engine="openpyxl") as w:
        pd.DataFrame({"Leia primeiro": texto}).to_excel(w, sheet_name="Leia primeiro", index=False)
        cab.join(perc).reset_index().to_excel(w, sheet_name="Percentis", index=False)
        cab.join(por90).reset_index().to_excel(w, sheet_name="Por 90", index=False)
        cab.join(blocos).reset_index().to_excel(w, sheet_name="Blocos", index=False)
        pad.to_excel(w, sheet_name="Padrão", index=False)
        clube.to_excel(w, sheet_name="Por clube", index=False)
    formatar(SAIDA)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print(cab.join(blocos).to_string())
    print(clube.to_string(index=False))
    print(pad[pad.Grupo == "Todos"].to_string(index=False))
    print(pad[pad.Grupo != "Todos"].query("`Percentil mediano` >= 70 or `Percentil mediano` <= 30")[["Grupo", "Indicador", "Jogadores", "Com percentil", "Percentil mediano", "Percentil mín", "Percentil máx"]].to_string(index=False))


if __name__ == "__main__":
    main()
