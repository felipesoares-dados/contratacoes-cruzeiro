"""Confere as observações que o Felipe escreveu no "Seu veredito" e "Sua observação" contra os dados do ogol (17/12/2026).

Os textos da coluna "O que os dados mostram" foram escritos à mão depois de calcular os números (jogos por ano, titularidade, minutos,
gols por 90, nota, técnico, valor). O resultado é uma das quatro categorias:
  Confirma | Confirma em parte | Não bate | Não dá para verificar
Entrada: relatorios/contratacoes_cruzeiro_pedrinho.xlsx (aba Gestão Pedrinho). Saída: relatorios/observacoes_conferidas.xlsx
"""
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

PASTA = Path(__file__).resolve().parent.parent
R = PASTA / "relatorios"

C, P, N, V = "Confirma", "Confirma em parte", "Não bate", "Não dá para verificar"
CONF = {
    "Cássio": (P, "Média muito boa confirmada: 98 jogos, todos como titular, nota 7,10 (47 jogos com 7 ou mais) e 71% dos minutos quando disponível. As falhas que resultaram em gols são observação sua e não estão nos dados do ogol, por isso vão para a camada qualitativa. A maior oscilação de nota do elenco (desvio de 0,72) é compatível, mas goleiro oscila mais por natureza."),
    "Kaio Jorge": (C, "ogol: 26 gols em 2025 e 26 em 2026, o 1º do elenco nos dois anos (2º lugar: Gabriel Barbosa com 13 em 2025 e Matheus Pereira com 16 em 2026)."),
    "Lautaro Díaz": (C, "42 jogos, 20 como titular, 4 gols em 1.790 minutos (0,20 por 90, contra 0,42 nos 2 anos antes) e nota 6,71 (era 6,98). Resultado financeiro estimado de −1,3 M€."),
    "Jonathan Jesus": (C, "2026: 43 jogos, 42 como titular, 3.515 minutos e nota 6,92. Em 2025 foram 31 jogos, 25 titular e nota 6,74. Valor de mercado atual acima do pago (+7,1 M€ não realizado, com valor de chegada a conferir)."),
    "Walace Souza": (P, "46 jogos, 22 como titular, 17% dos minutos possíveis, 1 gol e nota 6,75. A Itatiaia confirma afastamento por indisciplina desde abril de 2026. Peso, contusão anterior e expectativa não estão nos dados."),
    "Matheus Henrique": (P, "Nota 6,67 em 2026 (era 7,19 em 2024). Com Artur Jorge a nota é 6,73, melhor que com Jardim (6,64) e Tite (6,49), mas abaixo de Seabra (7,23) e Diniz (7,14). Irregular: sim. 'Rendeu mais com Artur Jorge': só em relação a Jardim e Tite."),
    "Fabrizio Peralta": (C, "8% dos minutos possíveis e −1,0 M€ de resultado estimado. A Itatiaia (11/12/2026) confirma grave lesão no joelho direito, cirurgia e volta em breve. A lesão é de julho de 2026, depois do período em que ele jogou no Cruzeiro: o fracasso vem dos poucos minutos em 2024 e 2025."),
    "Christian": (C, "Gols por 90 de 0,13 em 2025 para 0,30 em 2026 (8 gols em 2.440 min). Nota com Artur Jorge 7,08 contra 6,86 com Jardim. Com Artur Jorge fez 5 gols em 16 jogos, o maior número entre os contratados até a venda (10/07). Contra o elenco todo não dá para conferir. Venda: pago 4,0 M€, vendido por 9,6 M€."),
    "Rodriguinho": (C, "10 jogos, 400 minutos e 0 gol, 9% dos minutos possíveis. Esteve emprestado ao Ceará e ao Fortaleza."),
    "Dudu": (P, "Confirmado na imprensa: afastado do jogo contra o Vasco (27/04/2025), liberado dos treinos e rescisão amigável em maio de 2025, após 17 jogos e 2 gols (bate com o ogol). A acusação de que tentou derrubar o técnico veio de fontes não identificadas e foi negada por Dudu, Pedro Lourenço e Pedro Junio, então não a registro como fato. Pelo ogol ele foi titular contra o Palestino (24/04), por isso o relato de que foi barrado antes desse jogo não bate. Nota 6,85 não indica queda de nível."),
    "Yannick Bolasie": (C, "33 jogos, 5 como titular, 4 gols em 750 minutos (0,48 por 90) e nota 6,73. Rendeu como reserva, o que combina com 'entregou o que se esperava'."),
    "Gabriel Barbosa": (P, "13 gols em 2.282 minutos (0,51 por 90), nota 6,98, 2º artilheiro do elenco em 2025. A falha em momento decisivo não é medida pelos dados."),
    "Eduardo": (C, "Botafogo em 2024: nota 6,98 e 8 gols em 2.017 min (0,36 por 90). Cruzeiro em 2025: nota 6,76 e 5 gols em 1.889 min (0,24 por 90)."),
    "Fagner": (P, "Nota 6,98 em 2025 e 6,86 em 2026, 1 gol, 40% dos minutos quando disponível, 35 anos na chegada. Rendimento estável. A oscilação entre jogos bons e desastrosos não foi medida."),
    "Marquinhos": (P, "37 jogos, 11 como titular, 1 gol (0,07 por 90) e 18% dos minutos quando disponível: improdutivo, sim. Mas ficou fora do banco em 45% dos jogos (maior sequência de 41), em parte por lesão confirmada pela imprensa."),
    "Fabrício Bruno": (C, "Nota 7,23 em 2025 e 7,00 em 2026, gols de 5 para 2. Voltou a 7,10 (7,25 sem o jogo de 5 minutos) após reassumir a titularidade em nov/2026. 83% dos minutos possíveis. 'Líder do sistema' não é medido."),
    "Mateo Gamarra": (P, "Nota boa confirmada: 5 jogos, 378 minutos, nota média 7,08 (máxima 7,8) e 3 jogos com 7 ou mais. As falhas que quase geraram gols são observação sua (camada qualitativa). O Fracasso vem do pouco uso (8% dos minutos) e dessas falhas, não da nota."),
    "Wanderson": (P, "2025: 37 jogos, 30 titular, 0 gol, nota 6,78. 2026: 3 gols, nota 6,66 e só 5 como titular (758 min). 'Sem gols em 2025' e 'mais gols em 2026' batem. '2025 muito bom' vale como regularidade, não como nota alta."),
    "Luis Sinisterra": (C, "27 jogos, 4 gols em 906 min (0,40 por 90), nota 6,78. Esteve fora do banco em 53% dos jogos (sequência de 24). Lesão confirmada pela imprensa, por isso 'Ainda cedo' é coerente (no critério provisório eu o havia classificado como Pouco usado)."),
    "Ryan Guilherme": (P, "Vendido ao Rio Ave por 2,5 M€ (ogol) contra 1,4 M€ pagos (+1,1), imprensa fala em 1,8 a 2,5 M€. Mas jogou pouco (12% dos minutos), então foi bom financeiramente e fraco em campo, o que justifica o Meio-termo."),
    "Kauã Moraes": (P, "2025: só 5 jogos e 196 min. 2026: 12 jogos no 2º trimestre (nota 6,72) e queda forte depois (1 jogo no 3º trimestre, 3 jogos no 4º com nota 6,50). A queda de minutos é clara. '2025 bom' tem pouca base."),
    "Keny Arroyo": (C, "Nota média mensal sobe de cerca de 6,8 (jan a mar) para 7,1 a 7,4 (ago a out). 8 gols em 2026 (4 em 2025) e minutos de 780 para 3.145. 'Jogos grandes' eu não classifiquei."),
    "Neyser Villareal": (P, "28 jogos, 4 gols em 1.076 min (0,33 por 90, era 0,52 antes), nota 6,57, entre as menores de 2026. As lesões estão confirmadas. 'Acima da média' em posicionamento e arrancada não é medido, e a nota atual não o sustenta."),
    "Matheus Cunha": (P, "Nota 6,53 em 2026, a menor entre os contratados com 5 jogos ou mais (empatado com Marquinhos). Jogou 11 de 12 jogos como titular entre 15/03 e 25/04, enquanto o Cássio estava fora, e depois não jogou mais. 'Pior do Cruzeiro' não dá para afirmar porque só tenho as notas dos contratados."),
    "Chico da Costa": (P, "14 jogos, 4 titular, 383 minutos, 0 gol e nota 6,57. Custou 0,85 M€. 'Não deveria ter sido contratado' é opinião; os números não o contradizem."),
    "Gerson": (C, "53 jogos, 50 titular, 0 gol e nota 6,99 (era 7,22 antes). Valor de mercado de 27 para 18 M€ (−9,0)."),
    "Bruno Rodrigues": (C, "Só 445 minutos nos 2 anos antes (15 jogos), compatível com muitas contusões. Em novembro: nota 7,23 e 237 minutos, contra 6,5 a 6,85 nos meses anteriores."),
    "Gabriel Rojas": (P, "Pago 5,2 M€ contra valor de mercado de cerca de 4,0 (−1,2 pelo ogol). 19 jogos, 15 titular, 1 gol e nota 6,70. 'Poucos jogos bons no final' não foi medido por período."),
    "Gabriel Pec": (C, "1 jogo oficial (22/07/2026, titular, saiu aos 63 minutos), compatível com lesão grave."),
    "Zé Lucas": (C, "Assumiu a titularidade rápido: 13 titular em 18 jogos, primeiro como titular na 5ª partida do time após a chegada, nota 6,87 subindo a 6,98 em novembro. Pela idade (18 anos na chegada) o Ainda cedo é o mais justo, e foi para esse grupo."),
    "Luciano Rodríguez": (P, "8 jogos, 130 minutos, 1 titular e nota 6,60, com só 1 jogo de 7 ou mais. Poucos minutos para avaliar."),
    "Wesley": (P, "Gols confirmados: 3 em 598 minutos (0,45 por 90), nota 6,84, 5 jogos com 7 ou mais e só 5 como titular. 'Abaixo do esperado' e 'precisa de pré-temporada' são observações suas (preparo e adaptação, que o ogol não mede). Fica como Ainda cedo."),
    "João Costa": (C, "9 jogos, 287 minutos e nota máxima de 6,7, sem nenhum jogo de 7 ou mais."),
    "Matías Viña": (P, "Jogos ok confirmados: 8 jogos, 318 minutos e nota 6,88. O salário aparece na imprensa como tema, mas as versões divergem sobre quem paga (Cruzeiro, Flamengo ou River) e não achei valor oficial. A opção de compra é de US$ 4,5 milhões."),
}


def main():
    ws = openpyxl.load_workbook(R / "contratacoes_cruzeiro_pedrinho.xlsx")["Gestão Pedrinho"]
    cab = [c.value for c in ws[1]]
    lista = pd.DataFrame([[c.value for c in r] for r in ws.iter_rows(min_row=2) if r[0].value], columns=cab)
    linhas = []
    for r in lista.to_dict("records"):
        res, txt = CONF.get(r["Jogador"], (V, "Sem verificação feita."))
        linhas.append({"Jogador": r["Jogador"], "Seu veredito": r["Seu veredito"], "Sua observação": r["Sua observação"],
                       "Resultado da conferência": res, "O que os dados mostram": txt})
    df = pd.DataFrame(linhas)
    faltam = set(lista.Jogador) - set(CONF)
    print("sem conferência:", faltam)
    print(df["Resultado da conferência"].value_counts().to_dict())
    cab_f = PatternFill("solid", fgColor="1F3B6E")
    cores = {C: "C6EFCE", P: "FFEB9C", N: "FFC7CE", V: "D9D9D9"}
    with pd.ExcelWriter(R / "observacoes_conferidas.xlsx", engine="openpyxl") as xw:
        df.to_excel(xw, sheet_name="Conferência", index=False)
        w = xw.book["Conferência"]
        larg = [20, 13, 55, 17, 95]
        for i, c in enumerate(w[1], 1):
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = cab_f
            c.alignment = Alignment(wrap_text=True, vertical="center")
            w.column_dimensions[get_column_letter(i)].width = larg[i - 1]
        for row in w.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
            row[3].fill = PatternFill("solid", fgColor=cores[row[3].value])
        w.freeze_panes = "B2"
    df.to_csv(R / "observacoes_conferidas.csv", sep="|", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
