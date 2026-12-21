"""Monta a lista de conferência do Felipe: o que já foi resolvido (com fonte) e o que depende dele, por prioridade.

Entrada: dados/manuais/para_conferir.csv (lista mestre, 46 itens)
Saídas:  relatorios/conferencia_felipe.xlsx e dados/manuais/conferencia_status.csv
As fontes marcadas 'resumo de busca' foram achadas por busca na web; as páginas não foram abertas.
"""
import csv
from pathlib import Path

import pandas as pd

PASTA = Path(__file__).resolve().parent.parent
rs = list(csv.reader(open(PASTA / "dados" / "manuais" / "para_conferir.csv", encoding="utf-8"), delimiter=";"))
itens = {i: r for i, r in enumerate(rs[1:], 1)}

BS = " (resumo de busca; página não aberta)"
# Resolvidos: número do item -> (resolução, fonte)
RES = {
    1: ("Compra definitiva oficializada em 09/06/2025 (havia obrigação de compra após 18 jogos). Valor: 3,0 M€ (ge, via Soccerway) a 3,5 M€ (Itatiaia); o ogol tem 3,0. O balanço mostra R$ 19,4 mi ainda a pagar ao Arsenal em 31/12/2025. Mantém 'compra'.",
        "Itatiaia: cruzeiro-oficializa-compra-do-atacante-marquinhos-ex-arsenal; Soccerway: oficial, compra por três milhões de euros" + BS),
    2: ("A previsão inicial era de 8 a 9 meses, mas ele treinava com goleiros em julho e voltou ao banco em 19/08/2026. O fim do afastamento em 18/08 fica mantido.",
        "Itatiaia: em-evolucao-cassio-treina-com-goleiros-do-cruzeiro" + BS),
    5: ("Gabriel Barbosa foi emprestado ao Santos até o fim de 2026 (anunciado em 03/01/2026), salário dividido ao meio, contrato com o Cruzeiro até 2028. Opção de compra: versões divergem.",
        "Agência Brasil, 03/01/2026; Band, 03/01/2026" + BS),
    8: ("Walace NÃO foi vendido: está emprestado ao Vitória até o fim de 2026 (anunciado em 27/06/2026), sem opção de compra. O Cruzeiro seguiria pagando parte do salário (50% segundo uma fonte). Em dezembro o futuro dele segue indefinido.",
        "Portal Tela, 22/06/2026; Lance: clube-da-serie-a-anuncia-contratacao-de-walace" + BS),
    9: ("O empréstimo do Athletico-PR terminou no fim de 2025 (opção de compra não exercida, 5 jogos). Em 2026 ele foi emprestado do Athletico ao Olimpia.",
        "Itatiaia: athletico-pr-define-destino-de-gamarra-apos-fim-de-emprestimo-ao-cruzeiro" + BS),
    3: ("Sinisterra: a imprensa (30/05/2026) fala em compra oficializada em 30/05/2026, com 2,5 M€ do empréstimo (ago/2025) e 3,5 M€ da obrigação de compra, total de 6,0 M€ por 50% dos direitos. O ogol tinha 09/01/2026 e 3,7 M€. Troquei a coluna Efetivação para 30/05/2026 · 3,5 M€, mantendo o valor do empréstimo (2,5) em Valor pago. A opção de 5 M€ pelos outros 50% não está confirmada.",
        "Texto colado pelo Felipe (cita ge de 30/05/2026 e Central da Toca), TransferFeed e Publimetro (cerca de US$ 7 mi por 50%)" + BS),
    19: ("Seguem as datas que você enviou: pubalgia de jan a jul/2026 (aproximado) e trauma no pé de 11 a 22/03/2026. Como conversamos, a pubalgia limita o rendimento mas não afasta (Afastado = não).", "Felipe, 17/12/2026"),
    26: ("Mantidas as faixas de papel (Titular 60%, Rodízio 30%, Reserva 10%).", "Felipe, 17/12/2026"),
    27: ("Segunda leitura feita: o ogol (elencos de base e página de 61 jogadores) e notícias datadas só acrescentaram o goleiro Pedro Amaral (chegou em 02/12/2024), já incluído; o grupo A passou de 48 para 49. Gustavo Inácio (O Povo, 24/07/2026) e Gustavo Alves (ogol, 23/07/2026) são o mesmo jogador: Gustavo Alves Inácio, 19 anos, ex-Al Ahli. Hyud entrou no Cruzeiro por registro de 01/01/2026 sem transferência clara e ficou fora (provável formado no clube).",
        "ogol_base_conferencia.csv; O Povo, 24/07/2026; Itatiaia, 17/07/2024 (Akiles); busca" + BS),
    32: ("Mantidos os degraus da escada (relacionado, estreia, 500 minutos, 5 jogos como titular).", "Felipe, 17/12/2026"),
    38: ("Conferido na página de cada jogador: 29 das 33 páginas dos que não jogam mais pelo Cruzeiro mostram outro clube ou sem clube; 3 ainda estão no Cruzeiro (Ricardo, Felipe Goto e Lucas Emerick). Seis saídas faltavam na lista de transferências. Saídas no grupo A: 29 de 49 (59%). A imprensa não achou notícia das vendas do Geovane (Palmeiras) e do Luis Felipy (Internacional); no ogol elas existem, e a imprensa citou a ida de um lateral da base, Victor Jesus, ao Inter.",
        "ogol_base_conferencia.csv; busca de notícias" + BS),
    20: ("Você enviou o período (14/10/2025 a 29/10/2026) e a melhora depois da volta a titular. Já está registrado como 'Saúde (não física)'.", "Felipe, 17/12/2026"),
    33: ("Registros corrigidos: afastamento e rescisão confirmados; a acusação contra o técnico não é tratada como fato.", "Itatiaia, Band, GOAL (busca anterior)"),
    34: ("É a sua observação qualitativa e já está na camada qualitativa.", "Felipe"),
    40: ("Fato de calendário (sub-17 termina em 28/11 e sub-20 em 26/10): fica como aviso na planilha.", "Dados do ogol"),
    41: ("Balanços de 2024 e 2025 lidos nos PDFs.", "Diário do Comércio, 23/04/2025 e 25 a 27/04/2026"),
    42: ("Informativo: parecer com ressalva lido no PDF (ágio de R$ 561,9 mi sem teste e diferença de R$ 96,2 mi com a Associação).", "PDF de 2025"),
    43: ("Informativo: patrocínio bruto de R$ 50,7 mi para R$ 280,0 mi (nota 26 do PDF). Falta saber se é recorrente.", "PDF de 2025"),
    45: ("Resolvido junto com o item 1 (é compra).", "Itens 1 e PDF de 2025"),
    46: ("Resolvido: são dois credores no balanço e a soma está nas tabelas.", "Nota 16 do PDF de 2025"),
}
# Em aberto: número -> (prioridade, pergunta objetiva, efeito)
ABE = {
    37: ("Média", "O valor pago do Pec: o ogol tem 13,59 M€, a imprensa fala em R$ 60 mi (US$ 12 mi fixos mais bônus), cerca de 9,6 M€. Troco para R$ 60 mi?", "Valor pago e resultado financeiro"),
    36: ("Média", "As datas de chegada do ogol batem com a apresentação de cada um? (Exemplo: Matheus Cunha, cirurgia em janeiro e primeiro jogo em fevereiro.)", "Dias até estrear, ser titular e ter nota boa"),
    21: ("Média", "Quando voltaram Sinisterra e Gabriel Pec? O Pec ainda não tem jogo pelo Cruzeiro.", "% dos minutos quando disponível"),
    22: ("Média", "Conferir as datas das lesões de Marquinhos, Wanderson, Chico da Costa e Matheus Cunha (estão aproximadas).", "Minutos quando disponível"),
    39: ("Média", "Aceita 90 minutos para contar subida de nível e 25% de variação de minutos como mudança de ritmo?", "Tendência do ritmo (base)"),
    44: ("Média", "Walace: está emprestado ao Vitória. O saldo de R$ 26,3 mi a pagar à Udinese foi quitado ou renegociado? Há rescisão em curso?", "Retorno financeiro do Walace"),
    4: ("Média", "Fagner: empréstimo com efetivação em 09/01/2026 e saída anunciada em 10/12/2026. É isso mesmo?", "Tipo de contratação"),
    6: ("Média", "Matheus Cunha: chegou livre, foi operado em janeiro e emprestado ao Internacional em 18/07/2026. Confere?", "Janela de lesão e situação"),
    7: ("Média", "Lautaro Díaz: emprestado ao Santos e ao Racing, sem venda. Confere?", "Situação e resultado financeiro"),
    10: ("Média", "Rodriguinho: qual o valor da compra? Está sem valor no ogol.", "Valor pago e resultado financeiro"),
    11: ("Média", "Neyser: qual o valor da compra? Está sem valor no ogol.", "Valor pago e resultado financeiro"),
    13: ("Média", "Dudu, Bolasie e Eduardo: houve preço de saída (Atlético-MG, Chapecoense, Mirassol)?", "Resultado financeiro"),
    14: ("Média", "Ryan Guilherme: o preço da venda ao Rio Ave foi de 1,8 M€ ou 2,5 M€? O Cruzeiro manteve 10% dos direitos.", "Resultado financeiro"),
    12: ("Baixa", "Jonathan Jesus: valor de mercado de 0,30 M€ na chegada contra 1,43 M€ pagos. Confere no Sofascore ou no Simonetti?", "Valorização"),
    15: ("Baixa", "Valor de mercado atual de Pec, Rojas, Zé Lucas, Wesley, João Costa e Viña (usei o último valor de outro clube).", "Resultado não realizado"),
    17: ("Baixa", "Peralta: foi ruptura do LCA em 07/2026? Não achei confirmação (só 'grave lesão no joelho direito', Itatiaia 11/12).", "Descrição da lesão"),
    18: ("Baixa", "Neyser: a lesão de jan/fev foi no pé direito ou na coxa esquerda?", "Descrição da lesão"),
    23: ("Baixa", "Zé Lucas e João Costa (2025): minutos do resumo do ogol diferem em 90 e 1 minuto. Confere no Sofascore?", "Minutos"),
    24: ("Baixa", "Kaio Jorge (2026) e Fabrício Bruno (2024 a 2026): gols diferem em 1 ou 2 do resumo. Confere?", "Gols por 90"),
    25: ("Baixa", "Datas dos técnicos Larcamón e Seabra: só tenho o ogol.", "Pontos por técnico"),
    28: ("Baixa", "Janderson (José): medi a partir da compra definitiva (26/12/2024), e não do empréstimo (07/03/2024). Confere?", "Grupo A"),
    29: ("Baixa", "Davi Souza: entrada e saída para o Atlético-MG no mesmo dia (11/09/2024). Erro de registro?", "Grupo A"),
    30: ("Baixa", "Rafael e Angel ficaram fora do grupo A. Concorda?", "Grupo A"),
    31: ("Baixa", "15 contratados sem nenhum jogo de base no ogol: chegada recente ou lacuna?", "Escada"),
    35: ("Baixa", "Viña: quem paga o salário (Cruzeiro, Flamengo ou River)? É só leitura qualitativa.", "Observação qualitativa"),
    16: ("Baixa", "Informativo: o valor de mercado do ogol é estimativa e não inclui salário, luvas nem direitos retidos. Não há fonte aberta para isso.", "Resultado financeiro"),
}
assert set(RES) | set(ABE) == set(itens), sorted(set(itens) - set(RES) - set(ABE))
ordem = {"Alta": 0, "Média": 1, "Baixa": 2}
ab = pd.DataFrame([{"Nº": n, "Prioridade": p, "Tema": itens[n][0], "Assunto": itens[n][1], "O que conferir": q, "Onde conferir": itens[n][3], "Efeito se estiver errado": e, "Sua resposta": ""}
                   for n, (p, q, e) in ABE.items()]).sort_values(["Prioridade", "Nº"], key=lambda s: s.map(ordem) if s.name == "Prioridade" else s).reset_index(drop=True)
re_ = pd.DataFrame([{"Nº": n, "Tema": itens[n][0], "Assunto": itens[n][1], "O que ficou resolvido": r, "Fonte": f} for n, (r, f) in sorted(RES.items())])
with open(PASTA / "dados" / "manuais" / "conferencia_status.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.writer(fh, delimiter=";")
    w.writerow(["Nº", "Status", "Prioridade", "Assunto"])
    for n in sorted(itens):
        w.writerow([n, "Resolvido" if n in RES else "Em aberto", "" if n in RES else ABE[n][0], itens[n][1]])
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
cab = PatternFill("solid", fgColor="1F3B6E")
amar = PatternFill("solid", fgColor="FFF2CC")
leia = pd.DataFrame({"Leia primeiro": [
    "Lista de conferência do Felipe. A aba 'Em aberto' tem o que depende de você ou de uma fonte que eu não consigo ver (Sofascore, Simonetti Stats, conhecimento do clube). Preencha a coluna amarela 'Sua resposta', salve e me avise.",
    f"{len(ABE)} itens em aberto ({sum(1 for v in ABE.values() if v[0]=='Média')} de prioridade Média e {sum(1 for v in ABE.values() if v[0]=='Baixa')} Baixa; os 6 Alta foram respondidos em 17/12) e {len(RES)} já resolvidos. 'Média' = muda um número usado nas planilhas; 'Baixa' = detalhe.",
    "A aba 'Resolvidos' diz o que mudou e a fonte. As fontes marcadas 'resumo de busca' foram achadas por busca na web e as páginas não foram abertas por mim; vale confirmar as de maior efeito (Sinisterra, Pec, Walace).",
    "Depois que você responder, eu aplico as respostas nos dados e refaço as planilhas.",
]})
with pd.ExcelWriter(PASTA / "relatorios" / "conferencia_felipe.xlsx", engine="openpyxl") as xw:
    leia.to_excel(xw, sheet_name="Leia primeiro", index=False)
    ab.to_excel(xw, sheet_name="Em aberto", index=False)
    re_.to_excel(xw, sheet_name="Resolvidos", index=False)
    wb = xw.book
    ws = wb["Leia primeiro"]; ws.column_dimensions["A"].width = 150
    for row in ws.iter_rows(min_row=2):
        row[0].alignment = Alignment(wrap_text=True, vertical="top")
    for nome, larg in (("Em aberto", [5, 11, 11, 34, 70, 34, 34, 40]), ("Resolvidos", [5, 11, 34, 90, 60])):
        w = wb[nome]
        for i, c in enumerate(w[1], 1):
            c.font = Font(bold=True, color="FFFFFF"); c.fill = cab; c.alignment = Alignment(wrap_text=True, vertical="center")
            w.column_dimensions[get_column_letter(i)].width = larg[i - 1]
        for row in w.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        w.freeze_panes = "A2"
    w = wb["Em aberto"]
    for r in range(2, w.max_row + 1):
        w.cell(r, 8).fill = amar
print(ab.Prioridade.value_counts().to_dict(), len(RES))
