> **Diário do projeto** (antigo README): histórico de decisões, correções e pendências, em ordem de data. A visão de portfólio está no README.md da raiz.

# Contratações do Cruzeiro na gestão do Pedrinho

Objetivo: descobrir que perfil de jogador mais deu certo nas contratações do Cruzeiro desde que Pedro Lourenço (Pedrinho) assumiu a SAF
(29/04/2024) e montar, com o seu critério de sucesso e fracasso, um perfil ideal. Projeto de estudo e portfólio, separado do
`Futebol_Preditivo`.

## Estado (17/12/2026)

- [x] Decisões do Felipe (17/12/2026): a gestão conta a partir de 29/04/2024; entram todos os contratados (compra, livre e
      empréstimo), menos os direcionados para a base, que vão para um **segundo modelo** (a base está avançando?).
- [x] Lista de contratações: 34 na gestão do Pedrinho e 14 de referência (dez/2023 a 28/04/2024, ainda era Ronaldo).
      José (hoje Janderson, veio do Fluminense-PI para o sub-20) saiu para o modelo da base.
- [x] Perfil de cada jogador (posição, idade, nacionalidade) e jogos, gols e assistências pelo Cruzeiro por temporada.
- [x] API-Football testada (17/12/2026): chave ok, mas o **plano grátis só libera as temporadas 2022 a 2024** ("Free plans do not have
      access to this season"), mesmo a /leagues listando a cobertura de 2025 e 2026. Baixados os 45 jogos do Cruzeiro de 28/04 a dez/2024
      (escalação, minutos e nota por jogador) em `dados/brutos/api_football/`. 2025 e 2026 exigem plano pago ou outra fonte (ogol).
- [x] Base: a API-Football lista competições sub-20 e sub-17, mas nenhuma tem estatística por jogador.
- [ ] **Seu veredito** (sucesso, meio-termo, fracasso, ainda cedo) na planilha. Só você preenche.
- [x] Jogo a jogo por jogador no ogol (17/12/2026): `scripts/ogol_jogos.py` leu 142 páginas e gerou `dados/brutos/ogol_jogos_todos.csv`
      (6.147 jogos de 35 jogadores, 2021 a 2026; minutos, titular, entrada/saída, cartões, gols, nota). Conferido com o resumo do
      ogol: jogos e minutos batem, exceto Zé Lucas 2025 (90 min a menos) e João Costa 2025 (1 min); gols divergem em 1 ou 2 em
      poucas temporadas (inconsistência do ogol). Sem print: a Cloudflare barra o Chrome automatizado.
- [x] Decisão (17/12/2026): seguir só com o ogol. Sofascore e FotMob proíbem coleta; 365Scores limita a uso pessoal e proíbe copiar o
      conteúdo; Simonetti Stats é painel só para membros (privacidade), tem "Baixar imagem" e só a temporada 2026 visível.
- [x] Métricas por jogador (`scripts/calcular_metricas.py` → `relatorios/metricas_jogadores.xlsx`): presença, % de minutos possíveis,
      titularidade, nota, gols/90, pontos com e sem o jogador, histórico dos 2 anos antes da chegada, papel (regra provisória).
      Lista de jogos do time: `scripts/ogol_jogos_time.py` (189 jogos 2024–2026; os 45 de 2024 batem com a API-Football).
- [x] Técnicos por período (`scripts/ogol_tecnicos.py` → `dados/brutos/ogol_tecnicos_jogos.csv`): 189 de 189 jogos com técnico, trocas
      conferidas com a imprensa (Diniz, Jardim, Tite, Artur Jorge). Larcamón e Seabra só pelo ogol. Planilha com abas "Minutos por
      técnico", "Por jogador e técnico" e "Técnicos"; coluna "Sobrevive à troca de técnico" (30%+ dos minutos com 2 ou mais técnicos).
- [x] Lesões (17/12/2026, ideia do Felipe: Sinisterra joga pouco por lesões): o ogol só mostra a lesão atual na página do jogador, sem
      histórico. Estimativa por ausência: jogo do time com o jogador nem atuando nem no banco; colunas "% fora do banco", "Maior
      sequência fora do banco", "% dos minutos quando relacionado" e "Indisponibilidade provável" (15%+ dos jogos em sequências de 3+).
      14 de 34 marcados (Sinisterra 62% fora do banco, Pec 96%, Marquinhos 45%). Não distingue lesão de suspensão ou decisão técnica;
      confirmar no Sofascore/Simonetti ou na imprensa. API-Football /injuries no plano grátis só cobre 2022–2024.
- [x] Lesões conferidas na imprensa (17/12/2026) para os 14 marcados: 10 lesão confirmada, 1 parcial (Peralta, data a conferir), 1 só
      decisão técnica provável (Rodriguinho), 1 disciplinar (Walace), 1 sem notícia (Ryan Guilherme). Detalhe e links em
      `dados/manuais/lesoes_imprensa.csv` (aba "Lesões (imprensa)"). O proxy não pega lesões curtas (menos de 3 jogos).
- [x] Correção (17/12/2026, após o Felipe colar resumos de Peralta, Neyser e Ryan): jogos do Cruzeiro em que o jogador atuava emprestado
      por outro clube saem da janela (Christian 6 jogos, Rodriguinho 19; coluna "Jogos do time excluídos (emprestado)"). Christian passou
      de Rodízio para Titular; Rodriguinho caiu de 53% para 34% fora do banco. Ryan Guilherme foi vendido ao Rio Ave em 01/02/2026.
      Peralta: grave lesão no joelho direito e cirurgia em jul/2026 (depois da janela dele, que termina em fev/2025); LCA não confirmado.
      Neyser: ausências de jul-ago e set-out/2026 batem com os jogos do ogol.
- [x] Valor e vendas (17/12/2026): `scripts/ogol_valor_mercado.py` (histórico de valor de mercado e transferências de cada jogador, ogol) e
      `scripts/calcular_valor.py` → `relatorios/valor_e_vendas.csv` (aba "Valor e vendas"). Vendas realizadas: Christian (+5,6 M €) e Ryan Guilherme
      (+1,1 M €). O resto é resultado não realizado (valor de mercado − pago). Salários e luvas não entram; valor de mercado é estimativa.
- [x] Condições declaradas (lesão, disciplina, saúde): `dados/manuais/condicoes_adversas.csv` alimenta "% dos minutos quando disponível" e
      "Papel quando disponível". Kaio Jorge (pubalgia) e Fabrício Bruno (saúde, só categoria geral) aguardam datas do Felipe.
- [x] Lista "Para conferir" (`dados/manuais/para_conferir.csv`, aba na planilha): 25 itens que o Felipe confere no Sofascore, Simonetti Stats ou imprensa.
- [x] Segundo modelo (a base), 17/12/2026: `scripts/ogol_base_lista.py` (transferências e elenco do sub-20 id 27021 e sub-17 id 27022 no ogol),
      `ogol_base_jogos.py` (jogos 2024–2026 e valor de mercado) e `calcular_base.py` → `relatorios/base_metricas.xlsx`. Grupo A = 48 contratados para
      a base desde 29/04/2024; grupo B = 83 que já estavam (10+ jogos). Escada: relacionado, estreou, 500 min, titular (5+ jogos). Resultado: só
      2 dos 48 do grupo A chegaram ao profissional (Janderson 1 jogo, Gustavo Alves 14 min), contra 16% estreia e 5% titular no grupo B.
      Cuidado com o ogol: URL do jogador muda de nome (jose → janderson), use o número; S17 é código de base, não profissional.
- [ ] Falta: comparação sucessos x fracassos depois do veredito do Felipe, retrato do jogador ideal, dados do Kaio Jorge e Fabrício Bruno (Felipe pesquisa).
- Combinado (17/12/2026): em caso de dúvida, o Felipe consulta Simonetti Stats e Sofascore para validar; eu não automatizo nenhum dos dois
  (Sofascore proíbe coleta; Simonetti é só para membros). Se ele mandar prints ou números, eu comparo com o ogol.
- [ ] (descartado por ora) Jogo a jogo do Sofascore e similares: termos proíbem coleta; falta decidir (365Scores, prints do Felipe ou API paga).
- [ ] Valor de mercado atual e resultado das vendas.
- [ ] Comparar sucessos e fracassos e montar o retrato do jogador ideal.

## Arquivos

| Arquivo | O que é |
|---|---|
| `relatorios/contratacoes_cruzeiro_pedrinho.xlsx` | A planilha para avaliar. Abas: Leia primeiro, Gestão Pedrinho, Referência, Fora da lista, Saídas |
| `relatorios/contratacoes_cruzeiro_pedrinho.csv` | A mesma aba principal, em CSV (separador `;`) |
| `relatorios/metricas_propostas.md` | As métricas intermediárias e os limites do que dá para concluir |
| `dados/brutos/ogol_transferencias_cruzeiro_2024_2026.csv` | Entradas e saídas, como o ogol registra |
| `dados/brutos/ogol_jogadores_perfil.csv` | Perfil e carreira (jogos, gols, assistências) dos 53 jogadores |
| `scripts/montar_lista.py` | Refaz a planilha a partir dos dois CSV: `python -X utf8 scripts/montar_lista.py` |

## Fontes e cuidados

- ogol.com.br (o robots.txt permite). Leitura em ritmo leve, 1,5 a 2,5 s por página, em 17/12/2026.
- **Transfermarkt não foi usada**: o robots.txt dela bloqueia expressamente o Claude e outros robôs de IA.
- **Sofascore e FotMob não podem ser coletados**: os termos de uso proíbem extração e robôs (conferido em 17/12/2026).
  **FBref** mostra verificação anti-robô, que não vou contornar.
- Segunda fonte que permite coleta: **API-Football** (API oficial, plano grátis de 100 consultas por dia). Exige conta e chave
  criadas pelo Felipe, guardadas fora do OneDrive. Cobertura da Série A e das temporadas 2024 a 2026 ainda por testar.
- Conferência da lista com a imprensa (Itatiaia, Band, Trivela, TNH1, O Povo): bate nas janelas de meio de 2024, 2025 inteiro e meio
  de 2026; no início de 2026 só foram confirmados Neyser, Gerson, Chico da Costa, Fagner e Matheus Cunha.
- Valores de transferência do ogol são estimativas. "Efetivação" (compra depois de empréstimo) aparece na própria linha do jogador.
- Jogos, gols e assistências somam todas as competições, só pelo Cruzeiro profissional, desde a chegada.

## Pendências de dados para confirmar

- Marquinhos (jan/2025): o ogol registra compra de 3 M €; a imprensa falou em empréstimo do Arsenal.
- Lucas Villalba: chegou por empréstimo em fev/2024 (era Ronaldo) e foi comprado em jan/2025 (era Pedrinho). Está na aba Referência.

## Atualização 17/12/2026 (noite): Kaio Jorge e Fabrício Bruno (condições que limitam, sem afastar)
- Datas recebidas do Felipe e gravadas em `dados/manuais/condicoes_adversas.csv` (Afastado = não, o jogador atua). Kaio Jorge: pubalgia, período aproximado jan–jul/2026, mais 4 jogos fora por trauma no pé (11–22/03/2026). Fabrício Bruno: categoria geral "Saúde (não física)", 14/10/2025 a 29/10/2026 (sem detalhes, por ser dado sensível); o período inclui jogos no banco por decisão técnica.
- Novas colunas na aba Métricas: % titular e minutos por jogo com e sem o problema declarado (além da nota).
- Resultado (ogol): Kaio Jorge nota 6,96 com o problema contra 7,25 fora dele; Fabrício Bruno nota 7,00 no período contra 7,28 antes e 7,10 depois (7,25 sem o jogo de 5 minutos), ou seja, volta ao nível de antes após voltar a titular em nov/2026. Poucos jogos depois (5), leitura indicativa.

## Retrato do ideal (17/12/2026, provisório)
- `scripts/retrato_ideal.py` → `relatorios/retrato_ideal.xlsx` e `retrato_ideal.md`. Usa o "Seu veredito" do Felipe quando 10 ou mais estiverem preenchidos; sem isso usa critério provisório (% dos minutos quando disponível: 60%+ Muito usado, 30–60% Rodízio, <30% Pouco usado; chegados em meio de 2026 = Ainda cedo).
- Resultado provisório (27 comparáveis): muito usado = brasileiro, 22–30 anos (exceto Cássio), 8.800 min mediano nos 2 anos antes, não atacante; atacante é a posição mais difícil (1 de 13). Exceção importante: Kaio Jorge (914 min antes). Amostra pequena, só descritivo.
- [ ] Falta: veredito do Felipe e conferir a aba "Para conferir".

## Veredito do Felipe e conferência (17/12/2026)
- O Felipe preencheu o "Seu veredito" nos 34: Sucesso 5, Meio-termo 10, Fracasso 10, Ainda cedo 9 (o Zé Lucas passou de Sucesso para Ainda cedo a pedido do Felipe). `scripts/conferir_observacoes.py` confere cada observação contra o ogol (`relatorios/observacoes_conferidas.xlsx`): 16 confirmam, 18 confirmam em parte (Dudu: afastamento e rescisão confirmados na imprensa, acusação contra o técnico negada pelos envolvidos e não registrada como fato). Falhas do Cássio e do Gamarra, pré-temporada do Wesley e salário do Viña estão em `dados/manuais/observacoes_qualitativas.csv` (camada qualitativa).
- `scripts/retrato_ideal.py` agora usa o veredito (modo "Veredito do Felipe"). Retrato: comprado (5 de 5), jovem (4 de 5 com até 24 anos), brasileiro (4 de 5), com retorno financeiro (+5,6 M € mediana). Experiência deixou de separar (Cássio, Gerson, Fagner e Barbosa ficaram no Meio-termo). Comprado e até 24 anos: 4 sucessos, 3 fracassos, 2 meio-termo.
- Mudou: o retrato provisório (uso pelo técnico) dizia brasileiro, 22 a 30 anos, muita rodagem, não atacante.
- [ ] Falta: camada de ritmo (tendência contra o próprio jogador + observações qualitativas padronizadas), aplicar o retrato a alvos futuros.

## Camada de ritmo e tempo de adaptação (17/12/2026)
- `scripts/calcular_ritmo.py` + `scripts/modelo_ritmo.html` → `relatorios/ritmo_jogadores.xlsx` (abas Resumo, Série por jogo, Adaptação por grupo, Observações) e `ritmo_jogadores.html` (gráfico por jogador, filtros por veredito e tendência, faixas de afastamento e observações). Ritmo recente = últimos 10 jogos disponíveis contra o habitual do próprio jogador; 15 pontos percentuais de minutos = acima ou abaixo do próprio ritmo.
- Resultado: 7 acima, 14 no próprio ritmo, 10 abaixo, 3 sem base. Cássio (75% para 10% dos minutos, nota 7,11 para 6,40 com Artur Jorge), Kaio Jorge (61% para 89%) e Jonathan Jesus (39% para 78%) são os extremos.
- Tempo de adaptação desde a chegada (data do ogol): estreia, 1º titular, titularidade firme (60% de titular em 10 jogos), nota 7,0 em 10 jogos. Sucessos demoraram mais para estrear (mediana 1,5 mês contra 0,8 dos Meio-termo), mas os 5 chegaram à titularidade firme e à nota 7,0 (mediana 2,9 e 3,5 meses). Dos fracassos, 60% chegaram à firmeza e só 20% à nota 7,0.
- [ ] Falta: 3º modelo (ritmo de progresso da base), aplicar o retrato a alvos futuros, conferir datas de chegada.

## Contexto da SAF (17/12/2026)
- `scripts/analisar_saf.py` + `dados/manuais/saf_financeiro.csv` e `saf_compras_2024.csv` (saldo a pagar por atleta) → `relatorios/saf_contexto.xlsx` (finanças por ano, saldo a pagar x veredito, valor pago por veredito, ano a ano, desempenho do time).
- **Fonte oficial lida**: demonstrações financeiras do Cruzeiro SAF publicadas no Diário do Comércio (PDFs em `dados/brutos/balancos/`: 23/04/2025 para 2024 e 25 a 27/04/2026 para 2025, págs. 1 e 2).
- 2024 → 2025 (R$ mi): receita líquida 282,7 → 599,2 (patrocínio bruto 50,7 → 280,0); folha 200,4 → 362,3; prejuízo 169,9 → 114,9; aquisições de atletas (investimento) 331,9 → 364,0; aportes (AFAC + empréstimo) 200,8 → 269,1; passivo total (a "dívida" das reportagens) 1.310,7 → 1.363,7. Auditores com ressalva (ágio de 561,9 sem teste; diferença de 96,2 com a Associação).
- **Correção**: os R$ 183,2 mi que a Itatiaia chamou de "compras de 2024" são o saldo a pagar por compra de direitos em 31/12/2024 (nota 16); em 31/12/2025 o saldo era 154,6. O gasto do ano é a linha de aquisições (331,9 e 364,0). Saldo a pagar em 2025 por veredito: Sucesso 69,1 (Keny, Kaio, Christian), Fracasso 50,4 (Walace 26,3, Marquinhos 19,4, Lautaro 4,7), Meio-termo 23,1.
- Time (todas as competições desde 29/04/2024): aproveitamento 49% (2024), 58% (2025), 62% (2026); Brasileirão 44%, 61%, 63%.
- 2026 ainda sem balanço: só a estimativa do TNH1 (mais de R$ 290 mi em 9 contratações até julho).

## Ritmo da base — 3º modelo (17/12/2026)
- `scripts/calcular_ritmo_base.py` + `scripts/modelo_ritmo_base.html` → `relatorios/ritmo_base.xlsx` (Resumo por grupo, Contratados A, Comparação B, Períodos de 91 dias) e `ritmo_base.html` (barras de minutos por período e nível, grupo A).
- Cada jovem comparado com ele mesmo: períodos de 91 dias, minutos por nível (sub-17, sub-20/Copinha, profissional, outro clube), tendência dos últimos 182 dias contra os 182 anteriores (±25% de minutos; nível só conta com 90 min). Marcos em dias desde a chegada.
- Achados (descritivos): dos 31 contratados há 12 meses ou mais, só 3 ainda jogam pelo Cruzeiro (ogol); 22 aparecem jogando em outro clube (18 em base, 4 no profissional). Apenas 2 chegaram ao profissional (Janderson 48 dias até a 1ª relação, Gustavo Alves 118). No grupo B, 29% foram relacionados e 16% estrearam.
- 3 itens novos em Para conferir (saídas, corte de 90 minutos, recesso).

## Conferência da lista Para conferir (17/12/2026)
- `scripts/montar_conferencia.py` lê `dados/manuais/para_conferir.csv` (46 itens) e gera `relatorios/conferencia_felipe.xlsx` (abas Leia primeiro, Em aberto, Resolvidos) e `dados/manuais/conferencia_status.csv`.
- **14 resolvidos** (por busca na imprensa, páginas não abertas) e **32 em aberto** (6 Alta, 13 Média, 13 Baixa). A coluna amarela "Sua resposta" é do Felipe.
- Resolvidos com fonte: Marquinhos é compra definitiva (09/06/2025, 3,0 a 3,5 M€); Walace está emprestado ao Vitória até o fim de 2026 (não foi vendido); Gabigol foi emprestado ao Santos (03/01/2026); Gamarra voltou ao Athletico e foi emprestado ao Olimpia; Cássio voltou ao banco em 19/08/2026.
- Não confirmado: LCA do Peralta (só "grave lesão no joelho direito"). Divergente: Sinisterra (compra em 30/05/2026 pela imprensa x 09/01/2026 no ogol) e Pec (US$ 12 mi fixos, cerca de R$ 60 mi, x 13,59 M€ no ogol).
- Os dados do projeto ainda NÃO foram alterados com esses resolvidos: aguardam as respostas do Felipe.

## Respostas do Felipe e segunda pesquisa da base (17/12/2026)
- Mantidas as faixas de papel (60/30/10%) e os degraus da escada. Kaio Jorge segue as datas enviadas (pubalgia jan–jul/2026 como "limita, não afasta").
- **Sinisterra**: compra oficializada em 30/05/2026 (imprensa) por 3,5 M€, somados aos 2,5 M€ do empréstimo = 6,0 M€ por 50% dos direitos (ogol tinha 09/01/2026 e 3,7 M€). Coluna Efetivação ajustada na planilha; a opção de 5 M€ pelos outros 50% não está confirmada.
- **Lista da base**: `scripts/ogol_base_conferir.py` leu a página de 61 jogadores no ogol (29 do elenco de base fora dos grupos + 33 do grupo A sem jogo recente; `dados/brutos/ogol_base_conferencia.csv`). Faltava só o goleiro **Pedro Amaral** (chegou em 02/12/2024), incluído: grupo A = 49. Gustavo Inácio (imprensa) = Gustavo Alves (ogol), mesmo jogador, ex-Al Ahli. Hyud ficou fora (registro de 01/01/2026 sem transferência clara).
- **Saídas da base**: 29 de 49 (59%) já não estão no Cruzeiro, contra 48% pela lista de transferências; 6 saídas não estavam registradas (Vinicius Gugel, Gabriel Marcelino, Kauã, Gabriel João, Janderson, Kaique). Ricardo, Felipe Goto e Lucas Emerick continuam no clube sem jogos. Novas colunas em `ritmo_base.xlsx`: "Clube atual (página do jogador, 17/12)" e "Saiu do Cruzeiro (página do jogador)".
- Lista Para conferir: 20 resolvidos e 26 em aberto (13 Média, 13 Baixa; nenhum Alta). Notícias de 2019 a 2023 e a de Klebinho (2021, profissional) ficam fora da gestão.



## Alvos futuros (17/12/2026)
- `scripts/avaliar_alvos.py` lê `dados/manuais/alvos_futuros.csv` (nome, link do ogol, tipo de negócio, valor, estágio, fonte), coleta no ogol os jogos de 04/01/2025 a 31/12/2026 (`dados/brutos/ogol_alvos/`) e gera `relatorios/alvos_futuros.xlsx` (abas Leia primeiro, Alvos, Comparação).
- Pontua os 3 critérios do retrato (compra paga, idade até 24 anos na chegada, brasileiro). Tipo de negócio "A definir" = sem informação (não conta a favor nem contra). A aba Comparação coloca o alvo ao lado da mediana de Sucesso, Meio-termo e Fracasso.
- Alvos citados pela imprensa até 16/12/2026 (nenhum confirmado): Vitinho (lateral-direito, Botafogo, 27 anos, 7 a 8 M € pedidos; Itatiaia 15/12 e Central da Toca 16/12) e Lorenzo (lateral-esquerdo, Cuiabá, 19 anos, proposta de US$ 2 mi recusada em 20/11; Central da Toca 16/12). A imprensa só nomeia posições para o resto (lateral-direito, lateral-esquerdo e até 2 zagueiros; ataque e meio só com venda ou lesão).
- Resultado: Vitinho cumpre 1 de 3 (brasileiro; idade 27,5 não cumpre; compra sem informação), com 8.734 minutos fora da base nos 2 anos antes e nota ogol 6,87. Lorenzo cumpre 2 de 3 (idade 19,5 e brasileiro), mas só 1.942 dos 5.433 minutos são fora da base (3.401 no sub-20 e Copinha); nota 6,89.
- Cuidado: os 5 Sucessos incluem 1 zagueiro e nenhum lateral, então a comparação para laterais é fraca. Possíveis saídas citadas (Itatiaia 04/12 via Revista Oeste): Kaio Jorge (compromisso por escrito para facilitar saída em 2027), Otávio, Jonathan Jesus e Keny Arroyo (interesse europeu, sem proposta confirmada); Fagner sai (contrato termina 31/12/2026).

## Comparações do Simonetti Stats (17/12/2026)
O Felipe enviou 2 prints: Lorenzo (Cuiabá) x Gabriel Rojas (Cruzeiro) = 10 x 2 e Lorenzo x Kaiki (Como 1907) = 11 x 2 nos indicadores.
Números transcritos em dados/manuais/simonetti_comparacoes.csv e simonetti_resumo.csv. Limites: os valores parecem totais (não por 90 min), o período e os filtros não aparecem no print,
e o Rojas tem 1.181 min em 2026 no ogol contra 1.659 do Lorenzo na Série B: parte da vantagem pode ser volume de minutos. Só o gol de Lorenzo (1) bate com o ogol. Não verificado de forma independente.
Ideia combinada para ter métrica de estilo: o Felipe envia prints de laterais que o Artur Jorge usa; eu transcrevo, normalizo por 90 min com os minutos do ogol e comparo os alvos.

### Correção (17/12/2026, 2º envio de prints do Simonetti)
Os prints novos vêm POR 90 MIN e substituem os totais do 1º envio (dados/manuais/simonetti_por90.csv; os totais ficam marcados como substituídos).
Por 90 min o Lorenzo NÃO lidera: perde de Rojas por 4 x 10 e de Kaiki por 5 x 10; Vitinho perde de Fagner (6 x 9) e de William (3 x 12).
A estimativa por 90 que eu fiz antes com os minutos do ogol estava errada (ex.: duelos Lorenzo 6,7 x Rojas 5,3; no Simonetti é 6,00 x 6,50) porque o período do Simonetti não é o mesmo do ogol.
Minutos implícitos (total/por 90): Lorenzo ~1.845, Rojas ~969, Kaiki ~737. Conferências com o ogol que bateram: gols/90 do Vitinho (0,03) e do Lorenzo (0,05).
Limites: percentis/valores brutos entre ligas e contextos diferentes (Série B x A, posse do time); só 3 laterais que o Artur usa (Rojas no LE; Fagner e William no LD) como referência.

### 3º envio de prints do Simonetti (17/12/2026) e limite do relatório
O Simonetti do Felipe só tem 2026. Cuiabano (Vasco) e Víctor Gómez (Braga) foram laterais do Artur Jorge no passado, mas os números de 2026 deles são de OUTRO time e técnico: servem só como traços do jogador, não como o uso dele pelo Artur.
Lorenzo x Cuiabano 2 x 13 (duelos 6,00 x 11,28; aéreos 0,68 x 2,27). Vitinho x Víctor Gómez 8 x 7.
Referência limpa do estilo do Artur = jogadores do Cruzeiro em 2026 (mesmo técnico e mesma temporada): lateral esquerdo Rojas; lateral direito Fagner e William.
O passado dele (Braga, Botafogo, Al-Rayyan) entra só pelo ogol (idade, altura, minutos, titularidade).

### Correção sobre o alcance do Simonetti (17/12/2026)
O Simonetti TEM temporadas anteriores (o Felipe se confundiu antes): print "Resumo do jogador" do Vitinho com 25 anos no Brasileirão, 835 min (provável 2024, no Botafogo do Artur Jorge).
Esse formato traz 15 indicadores em 3 blocos (Ataque, Criação e posse, Defesa e duelos) com valor por 90, ranking e percentil entre os laterais do campeonato: é o melhor formato para comparar jogadores e temporadas.
Dados em dados/manuais/simonetti_resumo_jogador.csv. Artur Jorge no Botafogo: 11/04/2024 a 11/12/2024, 55 jogos (Brasileirão 38, Libertadores 12, Copa do Brasil 4, Intercontinental 1).
Conferido em 17/12 com Rojas, Fagner e William: "Dribles", "Duelos" e "Aéreos" da comparação são os mesmos números de "Dribles certos", "Duelos vencidos" e "Duelos aéreos vencidos" do resumo. O que muda é a TEMPORADA (a comparação do Cuiabano e do Víctor Gómez é de 2026, no Vasco e no Braga; o resumo é de 2024 e 2023/24).

## Perfil dos jogadores do Artur Jorge (17/12/2026) - scripts/coletar_artur_jorge.py e perfil_artur_jorge.py
Coleta ogol (309 páginas de jogos + 254 perfis) dos 6 clube-temporadas: Braga 22/23 e 23/24, Botafogo 2024, Al-Rayyan 24/25 e 25/26, Cruzeiro 2026. Resultado: relatorios/perfil_artur_jorge.xlsx.
Conferência dos minutos (soma dos jogadores x jogos x 990): dentro de ±5% em 5 dos 6 clube-temporadas; Al-Rayyan 2025/26 fica -13,7% (cobertura menor do ogol no Catar). 5 páginas com diferença de 1 min (e 1 de 180 min, Eduardo Pape) no resumo do ogol.
Usado = 15% ou mais dos minutos possíveis (Rotina 40%+; Rodízio 15-40%). Os laterais dele quase nunca passam de 40% (rodízio); por isso o perfil por posição usa Rotina + Rodízio.
Achados: (1) Zagueiro e goleiro têm tipo fixo (zagueiro ~187 cm e 27-30 anos nos 4 clubes; variação de 2,8 anos e 2,5 cm); lateral, ponta e meia central adaptam (variação de 4-11 anos e 4-10 cm). (2) Só o Gregore (volante) foi usado em 2 clubes dele (Botafogo 2024 e Al-Rayyan 2025/26: 4.850 min). (3) Kaiki FOI lateral esquerdo do Artur no Cruzeiro 2026 (16 jogos, 1.390 min, 100% titular, nota 7,01): corrige a frase anterior de que não era dele. (4) Vitinho no Botafogo 2024: 16 jogos, 100% titular, 1.186 min = 24% do total mas 69% dos minutos desde a chegada.
Alvos: Vitinho idade dentro e altura perto da faixa dos laterais direitos usados; Lorenzo (19,5) abaixo da faixa P25-P75 (25-31), mas o Artur usou LE jovens: Cuiabano 21,5, Hugo Neto 22,9, Kaiki 23,4.
Limites: 1 a 7 jogadores por posição e clube; variação menor que ~5 anos ou ~5 cm é ruído; descreve o TIPO de jogador, não o estilo de jogo.

## Estilo dos laterais do Artur Jorge (17/12/2026) - scripts/estilo_laterais.py, relatorios/estilo_laterais_artur.xlsx
5 prints "Resumo do jogador" transcritos (+ Vitinho): Cuiabano (Botafogo, Brasileirão 2024, overall 76), Víctor Gómez (Braga, Liga Portugal 2023/24, 73), William (Cruzeiro 2026, 72), Rojas (70), Fagner (70), Vitinho (Brasileirão 2024, 61, 835 min).
Temporadas deduzidas por idade e minutos do ogol (Simonetti conta ~8-12% a mais). Os números são da temporada inteira do jogador, não só do período com o Artur.
Padrão: chances criadas (mediana P84; 5 de 6 em P74 ou mais, só o Vitinho em P7) e xG (mediana P86; 4 de 6 em P79 ou mais); lateral esquerdo ainda mais ofensivo (xG P96, xA P95, chances P85). Defesa mista (recuperações: 3 em P91+, 3 em P18 ou menos): o lateral direito muda de tipo (Gómez construtor, William recuperador, Fagner assistente).
Vitinho 2024: destoa (criação P24, defesa P28; só xG P93 e dribles P84; overall 61 contra 70-76 dos outros); amostra pequena (835 min). Falta o Resumo dele de 2025/2026 e o do Lorenzo (Série B 2026) para a régua ser aplicada aos alvos.

### Alvos no formato Resumo (17/12/2026) - aba "Alvos por 90" e "Alvos resumo" de estilo_laterais_artur.xlsx
Vitinho 2026 (Brasileirão, 3.269 min, overall 70; em 2024 era 61): dentro da faixa (mín-máx por 90) dos laterais direitos do Artur em 13 de 15 indicadores; abaixo só em aéreos (0,63 contra 0,77-1,58). Percentis por bloco (ataque 25, criação 46, defesa 32) ficam abaixo de Gómez e William e perto do Fagner (overall igual: 70).
Lorenzo (Série B 2026, 1.845 min, overall 67): ofensivo compatível com Cuiabano e Rojas (xG 0,11 igual ao do Rojas; chances 0,63 dentro; dribles 1,27 acima), mas abaixo da faixa em TODOS os 5 indicadores de defesa e duelos (interceptações 1,80 contra 4,27-6,34; recuperações 3,12 contra 3,62-6,14; desarmes 1,46 contra 1,76-2,41; duelos 6,00 contra 6,50-9,28; aéreos 0,68 contra 1,21-2,51).
Cuidados: percentil do Lorenzo é entre só 8 laterais da Série B (P100 em duelos = 1º de 8), então a comparação justa é pelo valor por 90 min; faixa do lado esquerdo vem de só 2 jogadores (Cuiabano e Rojas); Série B e Série A têm ritmo diferente.

## Zagueiros (17/12/2026)
Perfil dos 21 zagueiros usados pelo Artur Jorge (15%+ dos minutos) em 6 clube-temporadas: altura mediana 187 cm (P25-P75 185,8-189,2; de 177 a 193), idade mediana 28,4 (P25-P75 24,2-31,7), 19% canhotos (4 de 21), 29% brasileiros (muda com o país), titular em mediana 88% dos jogos, nota mediana 6,92.
Padrão por clube-temporada: os 6 têm ao menos um zagueiro de 30+ anos entre os usados; 5 de 6 têm um de até 24 (no Botafogo 2024 o mais novo, Lucas Halter, tem 24,2); 4 de 6 têm ao menos um canhoto. Cruzeiro 2026: Fabrício Bruno (30,5, 191 cm), Jonathan Jesus (22,2, 187), João Marcelo (26,1, 189; lesão), Villalba (32, 177, canhoto).
Imprensa (nenhuma notícia confirma alvo para janeiro/2027): Igor Júlio (Brighton, contrato até jun/2027, Brighton pediu 6 M€; Itatiaia 22/05/2026, janela anterior; 7 jogos e 318 min em 2 anos) e Alexander Barboza (Botafogo, contrato até o fim de 2026, Palmeiras à frente em abril; 90min 23/04/2026). Jonathan Jesus: Benfica, Zenit, Betis e Real Sociedad interessados (Itatiaia 02/08/2026); contrato até jun/2029. Matéria da Trivela com Zé Ivaldo/Rodrigo Caio/João Basso é de 2023: ignorar.
Igor Júlio: 28,9 anos, 188 cm, canhoto = dentro da faixa de idade e altura. Barboza (31,8, 193 cm, canhoto) já é um dos zagueiros do grupo de referência (Botafogo 2024), então a comparação com ele é circular.

### Zagueiros no formato Resumo (17/12/2026) - `scripts/estilo_zagueiros.py` -> `relatorios/estilo_zagueiros_artur.xlsx`
8 prints transcritos em `dados/manuais/simonetti_resumo_jogador.csv` (Posição "Zagueiro ..."): Cruzeiro 2026 (Fabrício Bruno 78, Jonathan Jesus 77, João Marcelo 71, Villalba 70), Botafogo 2024 (Barboza 79, Bastos 71), Braga (Niakaté 73, temporada a confirmar) e José Fonte (Casa Pia, 41 anos: FORA da faixa, nao é do período do Artur).
Achado: os 7 zagueiros de referência NÃO têm um perfil único (defesa e duelos varia de P31 do Bastos a P89 do Barboza). Os indicadores que mais se repetem (P60 ou mais em 5 de 7): finalizações (mediana P73) e passes progressivos (P69; 11,55 por 90). Aéreos, interceptações, recuperações e participações em gols: 4 de 7. Percentil de gols, assistências e passes decisivos vem de poucos jogadores (zeros aparecem como traço): usar o por 90.
Jonathan Jesus (22 anos) é o único com progressivos baixos (P19) e defesa alta (P75, desarmes P100, duelos P96): se ele sair, o substituto "igual" (duelos) seria diferente dos outros zagueiros esquerdos dele (Villalba, Barboza e Niakaté têm progressivos P69 a P92). Sem prints do Igor Júlio e do Barboza atual, os alvos ainda não foram comparados em estilo.
`estilo_laterais.py` agora filtra só "Lateral" (carregar(prefixo)).

**Atualização (17/12/2026, José Fonte no Braga):** o Felipe enviou o Fonte do Braga (ZAG D, 40 anos, Liga Portugal, 1.582 min, overall 74) e disse que foi 2022/23 e 2023/24; o ogol só mostra o Fonte no Braga em 2023/24 (30 jogos, 2.668 min, todas as competições) - a confirmar. Agora são 8 zagueiros de referência (Braga com 2). O Fonte do Casa Pia (41 anos) continua fora da faixa.
Com 8: mais repetidos (P60 ou mais em 6 de 8): finalizações (mediana P73,5) e passes progressivos (P71,5); aéreos (P80) e recuperações (P75) em 5 de 8; dribles baixos (mediana P36; os 4 zagueiros direitos ficam em P17 a P26). Defesa e duelos continua sem perfil único (Braga 2023/24 mediana P50, Botafogo 2024 P60, Cruzeiro 2026 P60).

### Notebooks de andamento (17/12/2026) - pasta `notebooks\`
Gerados por `scripts/construir_notebooks.py` (recria os arquivos) e executados por `scripts/executar_notebooks.py` com o ambiente `Futebol_Preditivo\.venv` (pandas, seaborn, scikit-learn, jupyter_client; sem instalar nada). Só LEEM os CSVs prontos.
`Futebol_Preditivo\.venv\Scripts\python.exe -X utf8 -E scripts\executar_notebooks.py [Passo_02 ...]`
- Passo_01 dados e cobertura; Passo_02 contratações x veredito; Passo_03 ritmo; Passo_04 base (A x B); Passo_05 estilo do Artur (heatmaps Simonetti); Passo_06 teste honesto de machine learning (LOO, 25 jogadores, 5 sucessos: AUC 0,31, IC 90% 0,12 a 0,52 = sem sinal; serve de linha de base).
- Cobertura do ogol na base do Cruzeiro (sondagem 17/12): sub-20 com minutos confiáveis desde 2018 (2017 parcial, 2016 muito pouco), sub-17 desde 2019 (2018 parcial); jogo a jogo igual (testado em 2019). Hoje o projeto só tem 2024 a 2026.
- Falta para os modelos: ver o Passo 06 (mais casos 2018-2023 com veredito, lista de sucessos da base do Felipe, data de nascimento, desfecho de cada jogador, técnico na chegada, limitações com data).

### Base 2018-2023 e lista de sucessos da base (17/12/2026)
- `scripts/ogol_base_historico.py` (lista | perfis | converter) -> `dados/brutos/historico/`: transferências (427 linhas) e elencos (632 linhas, 346 jogadores) do sub-17 e do sub-20 de 2018 a 2023; perfil e carreira de cada jogador em coleta (cache `perfis_cache.jsonl`). 2020 tem menos minutos (temporada encurtada, hipótese não conferida).
- `dados/manuais/base_sucessos.csv`: 1ª lista do Felipe (22 nomes, vinda de resumos de busca com IA; colunas "ogol (link)" e "Conferido no ogol" a preencher). Por nome, 15 aparecem nos elencos de 2018 a 2026; sem aparição: Murilo Cerqueira, Mayke, Alisson, Lucas Perri, Estevão, Otávio, Kaiki Bruno (saíram antes de 2018 ou o ogol os registra em outra categoria/nome). Homônimos a resolver pelo link: Vitinho (Burnley, 2018, não é o Vitinho do Botafogo), Weverton, Rômulo, Arthur.

## 18/12/2026 — Setores do Artur e "onde estão hoje" os da base 2018–2026
- `notebooks/Passo_07_setores_do_artur_jorge.ipynb`: correlação de Spearman entre uso (% minutos desde a chegada) e idade, altura, nota, gols/90, brasileiro, canhoto, por setor (goleiro, defesa, meio, ataque), nos 202 jogador-temporada dos 6 elencos do Artur. Nota acompanha uso em todos os setores (+0,58 a +0,77; mão dupla); idade pesa no meio (+0,30) e ataque (+0,33); altura, nacionalidade e pé não pesam; idade x uso muda de sinal entre clubes (adapta-se ao elenco).
- `notebooks/Passo_05`: + correlação entre perfis de laterais (Simonetti) e entre indicadores.
- `scripts/classificar_base_historico.py` → `relatorios/base_historica_hoje.xlsx/.csv`: 461 jogadores que passaram pelo sub-17/sub-20 de 2018 a 2026 (ogol), clube e país de hoje, mercado provisório (Série A 2026 31, Europa forte 38, Europa outros 15, outros 31, Brasil outras divisões 150, só base 90, sem clube 106). Europa forte = ENG/GB, ES, IT, DE, FR, PT, NL (FORTES no script). Bandeiras de Inglaterra/Escócia vêm como imagem no ogol (parser corrigido).
- Seleções (18/12): `scripts/ogol_selecoes.py` coleta a página `/jogador/*/equipes` (clubes profissionais e de base + seleções principal e de base S15–S23 e olímpica) de 641 jogadores (461 base, 50 contratados, 130 do Artur) → `dados/brutos/selecoes/equipes_cache.jsonl` e `equipes_jogadores.csv` (5.596 linhas; 175 com alguma seleção). Colunas de seleção entraram em `base_historica_hoje.xlsx`.
- `notebooks/Passo_08_selecoes_de_base.ipynb`: quem saiu da base até 2023 e jogou por seleção de base: 38% hoje na Série A/Europa forte com 5+ jogos (5 de 13) x 7% de quem não foi (21 de 286), Fisher p=0,003. Geração 2024–26: 16% x 3% (p=0,036). Contratados: 21 de 53 com jogo pela seleção principal; 4 dos 5 Sucessos foram à seleção principal.
- Também disponível no ogol e ainda não coletado: estatísticas de time por partida (xG, posse, passes, cruzamentos, duelos) nas competições com cobertura (Libertadores confirmada). Estatística individual completa por partida não carrega por leitura simples (só o líder de cada quesito).
- API-Football em massa (18/12): `scripts/api_football_base.py` (`ligas | coletar [--max N] [--prioridade P] | converter | status`). 61 liga-temporadas em 3 prioridades (1: Série A 2022–26, Série B, Libertadores, Sul-Americana, Copa do Brasil, Mineiro, Portugal 2022–26, Catar 2024–26; 2: Argentina, Uruguai, Colômbia, Equador, Paraguai, Chile, Série C, Portugal 2ª; 3: 5 grandes da Europa, Holanda, Bélgica, Arábia). Respostas em `dados/brutos/api_football/raw/*.json.gz` (retoma sozinho); tabelas em `dados/api_football/*.parquet` (partidas, jogadores_partida, estatisticas_time, eventos, escalacoes, jogadores_temporada, lesoes). Testado no plano grátis com Série A 2024 (estatística por jogador: passes, passes-chave, duelos, desarmes, dribles, nota; lesões 1.668 registros). Plano grátis NÃO aceita `fixtures?ids` (lote de 20 jogos): o script cai para jogo a jogo sozinho. Custo: ~4.500 consultas em lote ou ~21.000 jogo a jogo (Pro = 7.500/dia, 1 a 3 dias). Mineiro e Série C sem estatística por jogador.
- Assinatura Pro: US$ 16 por 1 mês, sem renovação automática (volta ao grátis). Felipe paga em 19/12.
- API-Football, base e transferências (18/12): o script ganhou 10 competições de base do Brasil e da Conmebol na prioridade 1 (Brasileiro sub-20 A e B, sub-17, Copa do Brasil sub-20 e sub-17, Copinha, Mineiro, Paulista e Carioca sub-20, Libertadores sub-20) e 5 da Europa na prioridade 3 (Premier League 2, Primavera, Bundesliga sub-19, Júniores sub-19, Liga Revelação). Na base a API não tem estatística individual: vêm jogos, eventos (gols, cartões, substituições com minuto), escalações quando houver e totais por jogador. Transferências de todos os clubes da Série A e B (1 consulta por clube, histórico completo) → `transferencias.parquet`; teste: Cruzeiro = 429 jogadores, 1.001 movimentações (o endpoint funciona até no plano grátis). Custo total estimado: ~6.200 consultas em lote ou ~22.800 jogo a jogo.

## DECISÃO 18/12/2026 — projeto principal do portfólio: SCOUTING POR PERFIL
Pergunta: "dado o modelo de jogo de um técnico (Artur Jorge), quais jogadores de Série A, Série B, Libertadores, Portugal e Catar se encaixam em cada posição?"
Método: percentis por 90 min por posição (API-Football), perfil dos jogadores de rotina do técnico, busca de "gêmeos" por similaridade,
lista curta por posição com idade, minutos, valor. **Validação**: rodando com dados ANTERIORES à contratação, o modelo colocava no topo
quem o Artur de fato pediu/usou? Entregável: página de apresentação com 3 casos (lateral, volante, ponta) + texto de 1 página.
Segundo case: modelo da base multi-clube (Brasileiro sub-20). Contratações do Cruzeiro com veredito = capítulo/estudo de caso. Futebol preditivo = extra.

## 18/12/2026 — Copinha 2018-2023: onde estão hoje e teste do passado
- Script `scripts/copinha_onde_esta.py` (modelo com o Python do Futebol_Preditivo; planilha com `... excel` no Python do sistema). Saída `relatorios/copinha_onde_estao.xlsx`.
- Desfecho "chegou longe": alguma temporada depois da Copinha com 15+ jogos num clube da Série A daquele ano ou de país europeu forte. 612 de 5.121 jogadores (583 dos 4.439 que entraram em campo, 13%).
- Minutos em campo lidos da escalação do ogol (7 = entrou, 8 = saiu, minuto sem marca = gol; gols batem com o placar em 96% dos jogos). Gols por 90 só com 90+ minutos (mesma lógica Simonetti/StatsBomb).
- Teste do passado (logística, validação cruzada 5 partes): AUC 0,78 contra 0,50 do chute fixo; entre os 10% mais bem avaliados, 48,6% chegaram longe (base 13%).
- Sinais mais fortes: jogar por clube da Série A naquele ano, ser mais novo na Copinha, ir longe no torneio, minutos e titularidade. Idade relativa (trimestre de nascimento) quase não pesa.
- Cuidados: 2018 tem quase só titulares no ogol (taxa inflada); 2022-23 tiveram menos tempo para chegar; altura e posição são as de hoje.

## 18/12/2026 — Lorenzo x laterais esquerdos do Artur (prints Simonetti, por 90)
- Referências: Cuiabano (Botafogo 2024, 1.832 min) e Gabriel Rojas (Cruzeiro 2026, 969 min). Lorenzo: Cuiabá, Série B 2026, 1.845 min.
- Dentro da faixa dos dois ou acima: finalizações, xG, chances criadas, passes decisivos, passes progressivos; dribles certos acima dos dois (1,27).
- Abaixo dos dois: gols, assistências, xA (0,08 x 0,23–0,31), interceptações (1,80 x 4,27–6,34), recuperações, desarmes, duelos, aéreos.
- Leitura: perfil de condução e drible, com último passe e números defensivos abaixo do que o Artur teve no lado esquerdo.
- Ressalvas: Série B (outro nível), 19 anos, só 2 referências e 8 laterais no grupo do percentil dele (percentil grosseiro: 100 em duelos com 6,00 por 90, menos que o Rojas). Ações defensivas dependem da posse do time (não ajustado). Comparar por 90, não por percentil.
- Laterais DIREITOS do Artur (Vitinho 2024, Víctor Gómez Braga, Fagner e William 2026): o Lorenzo fica dentro da faixa em quase tudo e acima em gols, xG e finalizações. Abaixo dos quatro só em interceptações (1,80 x 2,56–7,61), recuperações (3,12 x 3,53–6,21) e aéreos (0,68 x 0,77–1,58).
- Contra os 6 laterais do Artur juntos: interceptações e recuperações abaixo de todos. É o sinal mais consistente da comparação.
- Lorenzo na base (ogol): Sub-20 2025 25 jogos/1.875 min/1 gol (titular); Copinha 2025 (3 j) e 2026 (4 j, 360 min); Sub-20 2026 12 j/3 gols; 1 jogo pela Seleção Sub-20. O ogol não tem ações defensivas.
- API-Football: nenhuma liga Sub-20 brasileira tem estatística de jogador (só jogos, escalações e substituições). Teste possível com a API: Lorenzo contra TODOS os laterais da Série B 2026, jogo a jogo (tendência na temporada) e contra o outro lateral do Cuiabá (efeito do time).
- 18/12: 2º print do Lorenzo no Simonetti, como LWB (ala esquerdo). Mesmos valores por 90 e mesmos 1.845 min da Série B 2026: não é dado de base, muda só o grupo (6 alas). Overall 55 (era 67 entre 8 laterais). Entre os 6 alas: último em interceptações, xA, participações e aéreos; 2º em dribles.
- Hipótese nova: o Simonetti classifica o Lorenzo como ala, o que sugere Cuiabá com 3 zagueiros. Ala joga mais alto e intercepta menos; o Artur usou linha de 4 nos clubes. Conferir a formação do Cuiabá nas escalações da API (campo formation).
- 18/12 (NÃO VERIFICADO, texto de busca com IA colado pelo Felipe por curiosidade): Cuiabá 2026 de Eduardo Barros (ex-auxiliar do Diniz) em 4-3-3/4-2-3-1, saída curta e posse; defende em 4-1-4-1 ou 4-4-2. Se for verdade, derruba a hipótese de 3 zagueiros (o "LWB" seria só rótulo do Simonetti) e reforça outra: time de posse passa menos tempo sem a bola, então qualquer lateral dele tem menos chances de interceptar/recuperar por 90. Teste com a API: formação de cada jogo (escalações) e ações defensivas ajustadas pela posse (posse do jogo vem nas estatísticas da partida).

## 19/12/2026 — Testes do Lorenzo com a API-Football (Série B 2026)
- `scripts/api_laterais.py`: função de cada titular pela grade da escalação (lateral em linha de 4; ala em linha de 3 ou 5), estatísticas só dos jogos nessa função, ações defensivas também ajustadas pela posse (x 50/(100-posse)). Saídas: dados/tratados/api_laterais_jogo.parquet, api_laterais_serieb2026.csv, api_laterais_artur.csv.
- Formação do Cuiabá (escalações da API): 3-4-2-1 em 25 de 38 jogos; outras com 3 ou 5 atrás em mais 7. O Lorenzo foi titular como ALA ESQUERDO (grade 3:1) em 16 jogos, 1.433 min. O texto da busca com IA (4-3-3) estava errado; o rótulo LWB do Simonetti estava certo.
- Teste 1 (48 laterais/alas da Série B com 900+ min; 12 alas): dribles certos 1,26/90 (P96 entre todos), desarmes 2,32 (P87), raramente driblado (0,19). Interceptações 0,75 = o menor entre os 12 alas; com ajuste de posse igual (0,70). Posse média do Cuiabá nos jogos dele: 50,5% (não é time de muita posse: o ajuste não explica).
- Teste 2 (outros alas do Cuiabá): Railan 1,55, Marlon Lopes 1,49, Igor Inocêncio 0,97 interceptações/90. A diferença é do Lorenzo, não do time.
- Teste 3 (jogo a jogo, 1ª x 2ª metade dos 16 jogos): na 2ª metade caíram interceptações (1,01→0,50) e desarmes (2,90→1,75) e subiram dribles (0,5→2,0) e passes decisivos (0,88→1,63); o Cuiabá teve mais posse nesses jogos (até 74%). Ficou mais ofensivo, não "pior".
- Contra 12 laterais do Artur na Série A pela API (Botafogo 2024, Cruzeiro 2026; técnico aparece como "Artur Jorge" e "Jorge Artur": nome não é chave confiável): o Lorenzo fica DENTRO da faixa em todas as 8 métricas. Interceptações abaixo da mediana (0,75 x 1,28), mas acima de Vitinho, Damián Suárez e Fágner.
- Lição: com 6 referências do Simonetti ele ficava "abaixo de todos"; com 12 da API, não. E as fontes medem diferente (interceptações/90 do Lorenzo: Simonetti 1,80, API 0,75). Nunca misturar fontes na mesma comparação.

## 19/12/2026 — Qualidade dos dados da API (jogadores_partida, 569.899 linhas)
- 149.420 linhas sem minutos = reservas que não entraram: sair da análise.
- Nulos: a API grava null quando o jogador não fez a ação (gols 77% nulos, interceptações 54%): para contagens, null = 0. Nota nula em só 1,7% dos que jogaram (ausência de verdade). Cobertura por liga: nota e passes em 91–100% em todas.
- Duplicados (jogo, jogador): 1.455 linhas; 1.295 com player_id = 0 (id vazio na API) e o resto em ids repetidos; 710 dessas têm minutos. Tratar antes de agregar.
- Outliers: nada impossível (minutos máx. 123 = prorrogação; passes máx. 175; interceptações máx. 12). Nota abaixo de 4 em 8.547 linhas, concentrada em quem jogou pouquíssimo: usar nota só com mínimo de minutos.

## 19/12/2026 — Passo 09 (Copinha) e vazamento da altura
- Notebook `Passo_09_copinha_quem_chega_longe.ipynb` com as 10 etapas (coleta → limites). `construir_notebooks.py` agora aceita filtro (`Passo_09`) para recriar só um notebook.
- Vazamento: altura do perfil ATUAL vazia em 44,7% de quem não chegou longe x 6,3% de quem chegou. Com aviso de "altura vazia" o AUC iria a 0,828 (falso). Altura retirada de `copinha_onde_esta.py`: AUC 0,781 → 0,779; top 10% 48,6% → 45,3%. `copinha_onde_estao.xlsx` refeito.
- Validação no tempo (treino 2018–2020, teste 2022–2023, 1.930 jogadores): AUC 0,773; 41,5% dos 10% mais indicados chegaram longe x 10,4% da média.
- Censura: 2023 tem 8,6% (só 3 temporadas para chegar); 2018 tem 23,6% (quase só titulares registrados). Setor também vem do perfil atual (ficou; preenchido para todos).

## 19/12/2026 — Passo 06 (contratações) refeito nas 10 etapas
- Valor pago: vazio em livre/empréstimo = 0 (correto); compra sem valor divulgado (Rodriguinho) = desconhecido, não 0.
- Mann-Whitney (25 jogadores, 5 sucessos): idade p 0,062, valor pago p 0,045; jogos/minutos/nota/gols antes p 0,58–1,0. Seis testes: ~26% de chance de um p < 0,05 por acaso.
- AUC leave-one-out 0,31 é artefato: com rótulos embaralhados a média é 0,39 (300 sorteios); 64% dos sorteios iguais ou melhores que o real. 5 partes x 200: mediana 0,44 (0,33–0,53). Sem sinal.
- Retrato (compra + até 24 anos + brasileiro): 3 de 7 sucessos x 2 de 18, mas circular (tirado dos mesmos 5). Teste real = vereditos dos 9 "Ainda cedo".
- Tabela de "o que falta para a base" saiu do Passo 06 (coberta pelo Passo 09).

## 19/12/2026 — Passo 10 (scouting por perfil com a API)
- `scripts/api_perfis.py`: 569.899 linhas → tira 157.697 sem minutos, 726 player_id 0, 50 duplicados; nota 0 (93) vira vazio; contagens vazias = 0. Saída `dados/tratados/api_perfis_temporada.parquet` (35.382 jogador-temporada; 11.047 com 900+ min). Registro em `referencias/api_perfis_tratamento.csv`.
- Função pelo grid (heurística, 7 funções; formação desenhada pelo próprio grid): 95,9% dos titulares. Confere com a posição da API (zagueiro=D, centroavante=F); alas e meias abertos a API chama de M.
- 17 métricas em percentil dentro de liga + temporada + função (grupos com 8+). Reconhecimento do mesmo jogador no ano seguinte: mediana 4,8% da fila (sorteio 50%), 51% entre os 5% mais parecidos (2.304 testes).
- Estabilidade ano a ano (Spearman): dribles tentados 0,90, passes 0,88 … gols 0,60, nota 0,45, assistências 0,43, % drible certo 0,31.
- Gêmeos (2025–2026, Brasil + América do Sul, até 25 anos): Luiz Henrique → Santino Andino, Kaio César, Alex Luna…; Marlon Freitas → Evertton Araujo, Ronaldo Pájaro, Sandry…; Cuiabano → Javier Mena, Ezequiel Cannavo, Kaiki…
- Falta: ajuste de nível de liga (percentil é relativo à própria liga).

## 19/12/2026 — Passo 11 (nível das ligas)
- `scripts/api_nivel_ligas.py`: 617 trocas de liga na mesma função (508 jogadores, 600+ min cada, temporadas iguais ou vizinhas, copas fora). Ridge (alfa 3) com efeito por liga + "1 ano a mais"; referência Série A. Saídas `referencias/nivel_ligas_fatores.csv` e `nivel_ligas_validacao.csv`.
- Nota (mesmo jogador): Premier −0,275; La Liga −0,129; Bundesliga −0,129; Itália −0,100; França −0,089; Portugal +0,008; Argentina +0,045; Saudita +0,062; Série B +0,148; Bélgica +0,147; Colômbia/Equador +0,193; Chile +0,233. Bootstrap 300x por jogador para os intervalos.
- Validação (5 partes por jogador, erro absoluto na liga nova): driblado −14,5%, duelos −12,5%, % passe −10,4%, nota −10,0%, chutes −7,6%, passes −6,2%, gols −3,9%; assistências, passes decisivos, interceptações, bloqueios, % drible pioram → sem ajuste (regra: ≥ 3%).
- Viés de seleção Série A↔B: quem subiu +0,22 de nota na B; quem caiu +0,08.
- Gêmeos dedup por jogador (Passo 10 e 11). Com nível: Luiz Henrique → Kaio César, Lucas Ronier, Alex Luna, Allan, Alysson, Talles Magno.

## Gêmeos para as posições do Cruzeiro (19/12/2026) - `scripts/api_gemeos_cruzeiro.py` → `relatorios/gemeos_cruzeiro.xlsx`
- Posições da janela (imprensa): lateral-direito, lateral-esquerdo, zagueiro. Lado pela coluna do grid da API (coluna 1 = esquerda; conferido com Kaiki, Cuiabano, Alex Telles x Fagner, Vitinho). Zagueiro: coluna antes do meio = esquerdo (bate com o Simonetti: Jonathan Jesus e Villalba esquerdos, Fabrício Bruno e João Marcelo direitos).
- Referências do Artur (600+ min na função): Braga 2022 e 2023, Botafogo 2024, Cruzeiro 2026 (Al-Rayyan fora: Catar com poucas trocas). Perfil = média dos percentis com nível ajustado (Passo 11), pesada por minutos.
- **Ele tem padrão por posição?** Distância de cada referência ao perfil feito sem ela x distância de um jogador qualquer da Série A: lateral-direito 24,7 x 32,1 (só 6% da Série A fica mais perto: padrão claro); lateral-esquerdo 29,0 x 31,8 (34%: fraco); zagueiro 31,6 x 31,3 (53%: sem padrão, ele usa tipos diferentes). Por isso os zagueiros têm aba "um a um" (gêmeos de cada zagueiro do Cruzeiro 2026).
- Perfil do lateral-direito do Artur: passes decisivos P68, desarmes P65, gols P9 (lateral que cria e marca, não finaliza).
- Alvos da imprensa: Vitinho (Botafogo 2025) 2º de 150 laterais-direitos (80% parecido; continua 2º com 79% se ele sair do perfil, onde entrava pelo Botafogo 2024). Lorenzo (Cuiabá, Série B 2026) 94º de 134 (64%): depois do desconto da Série B, nota P23; muito acima do perfil em dribles tentados (P95), chutes (P83) e % de passe certo (P85), muito abaixo em interceptações (P16), passes (P10), faltas sofridas/cometidas e assistências (P0).
- Candidatos: 2025-2026, 900+ min, até 28 anos, América do Sul e Portugal, fora do Cruzeiro. "Parecido" mistura estilo e nível; a nota equivalente fica ao lado.
- `api_nivel_ligas.py`: imports do sklearn foram para dentro das funções (f/f_inv e constantes rodam no Python do sistema).
- Notebook `Passo_12_gemeos_posicoes_do_cruzeiro.ipynb` (10 etapas, roda em ~20 s). Validação fora da amostra: perfil só com Braga e Botafogo; jogadores do Cruzeiro 2026 no ranking da Série A 2026 da posição: Fagner 3%, Fabrício Bruno 12%, Rojas 24%, Kaiki 37%, Jonathan Jesus 37%, Villalba 42%, William 43%, João Marcelo 79%; mediana 37% (acaso 50%). Ressalva: Fagner, William, Kaiki e Fabrício Bruno já estavam no elenco (escalar ≠ escolher).
- Com o limite de 28 anos, o 4º lateral-direito é Lucas Rodrigues (Ferroviária, Série B 2025, nota P57).

## 19/12/2026 — Copinha vira o foco; ampliação da coleta
- Felipe: a Copinha é o projeto mais promissor. Pedido: analisar todos os jogadores das últimas edições, achar o padrão e montar uma lista de observação para a Copinha 2027.
- Coleta no ogol ampliada (`scripts/ogol_copinha.py`): edições 2015–2026 (2021 não houve), TODAS as fases. A 1ª fase fica nas páginas de cada grupo (32 grupos por edição). Ordem: 2026, 2025, 2024 primeiro; depois as antigas. Perfis dos jogadores recentes primeiro.
- Ids do ogol: 2015 75088, 2016 92915, 2017 102499, 2024 180577 (copinha-2024), 2025 193105, 2026 209727, 2027 229489 (atual; só entra depois dos jogos, porque jogo sem escalação fica no cache vazio).
- API-Football tem pouco da Copinha (304 jogadores em 2025, 21 em 2024, 8 em 2026): fonte principal continua o ogol.
- Idade: em 2023 a regra era nascidos de 2002 a 2007 (ano da Copinha − 21 até − 16). Para 2027, provavelmente 2006 a 2011 — CONFIRMAR no regulamento da FPF.
- Plano do modelo: sinais novos sem vazamento (já estreou no profissional antes da Copinha, seleção de base antes, força da base do clube só com edições anteriores, participação nos minutos do time, fase atingida com a 1ª fase = 0). Validação no tempo: treino 2015–2020, teste 2022–2023. 2024–2026 só recebem nota (desfecho ainda não maduro).
- Lista 2027 em duas etapas: pré-lista (nascidos 2006+ que jogaram 2024–2026) e atualização diária durante a Copinha (2 a 25/01/2027).
- API-Football: plano ampliado no mesmo dia (Série A 2018–2021, Série B 2020–2023, Sul-Americanas e Europa 2022–2024, mais Turquia, Grécia, Ucrânia, Rússia, Japão, MLS, México e Peru); coleta religada.
- 19/12: Passo 02 e 03 com nomes nos gráficos (pedido do Felipe: 'fico sem saber quem é quem'). Novos ajudantes em notebooks/src/graficos.py: pontos_com_nomes (pontos por grupo com nome ao lado, alternando lados e empurrando nomes encavalados) e calor_com_nomes (nomes dentro do quadrado + tabela 'quem é quem'). Padrão daqui em diante: gráfico de jogadores sempre com nome.
- 19/12: Passo 04 com nomes (barras da escada, tabela 'quem subiu', nomes de quem estreou na dispersão) e composição do grupo A: 49 = 32 sub-17 + 17 sub-20, 23 já saíram, exposição mediana 19 meses; só Janderson (José) e Gustavo Alves estrearam. Grupo B filtrado por 10+ jogos no sub-20 (já perto da idade de subir): comparação A x B não é justa sem separar idade/categoria. A ordem da escada no notebook agora inclui 'Chegou a 500 minutos' (estava faltando; ninguém nesse degrau hoje).
- 19/12: Passo 04 separa o grupo A pela categoria de chegada (sub-17: 32, 0% estreou; sub-20: 17, 12% estreou = Gustavo Alves e Janderson (José)) contra o B (10+ jogos no sub-20: 16% estreou e 5% virou titular). Aviso de idade/categoria no topo do notebook para não gerar leitura equivocada. Passo 05: nomes no quadro físico, barra de cores fora da árvore e 4 gráficos de pares de indicadores com nome de cada lateral.
- 19/12: Passo 05 com as duas correlações (entre laterais e entre indicadores) em meia matriz, sem diagonal e sem linha/coluna vazia; a ordem dos laterais segue o agrupamento do clustermap (a árvore não aparece mais). Código levado ao construtor a pedido do Felipe.
- 19/12: Passo 06 com nomes no gráfico 'antes da chegada por veredito' (grade 2x2, mediana atrás dos nomes); a figura relatorios/imagens/contratacoes_antes_por_veredito.png do README foi regravada junto.

## 19/12/2026: base separada em projeto próprio (Base_Copinha)

- A base (sub-20 e abaixo), a Copinha e a lista de observação 2027 foram para `../Base_Copinha` (detalhes no diário de lá). Backup em `08_Projetos/_backups/Contratacoes_Cruzeiro_antes_da_separacao_2026-12-19.zip`.
- Notebooks do profissional renumerados sem buracos: 05→04 (estilo do Artur), 06→05 (machine learning), 07→06 (setores), 08→07 (seleções dos contratados, só a pergunta das contratações), 10→08 (scouting API), 11→09 (nível das ligas), 12→10 (gêmeos). As versões antigas foram para a Lixeira.
- O Passo_01 perdeu as células de cobertura da base (foram para o Passo_02 do Base_Copinha).

## 19/12/2026: contratações de toda a Série A e B (Passo 11)

- Pedido do Felipe: ampliar as contratações para os clubes da Série A e B pela API (escolhido entre isso e a era Ronaldo/SAF).
- `scripts/api_contratacoes_mercado.py` monta a tabela das escalações: contratação = 1ª aparição por um clube da A/B vindo de outro clube há até 400 dias. Ficam fora: sem histórico, histórico antigo, retorno.
- Regra objetiva de sucesso: titular em 40%+ dos jogos do clube nos 365 dias seguintes. Conferida contra o veredito do Felipe (Cruzeiro, 19 com 12 meses): 4/4 Sucessos passam, 0/7 Fracassos passam, Meio-termos 3/8.
- Erro da API: 52 lados de jogo com times trocados (ex.: Copa do Brasil 2025 oitavas) geravam ~300 contratações falsas de 1 jogo. Corrigido por `corrigir_lados_trocados` (lado com >50% de jogadores do adversário é trocado). Estatística por jogador agora junta só por jogo + jogador.
- Resultado: 3.439 contratações com 12 meses; 31,6% sucesso. Treino 2018–2023, teste 2024–2025: AUC 0,664 (melhor variável sozinha 0,596); décimo de cima 54%, de baixo 7%; permutação 0/200.
- Pendente: nível da liga de origem (Passo 09), força do clube de destino, concorrência na posição; refazer quando a coleta ampliada da API (Europa 2022–2024 etc.) terminar.
- 19/12 (cont.): três sinais a mais no Passo 11 (seção 7b), todos só com informação da chegada: nível da liga de origem (inflação da nota, Passo 09; nota ajustada), força do clube (ppg da temporada anterior + estava na A), concorrência na posição (titulares 40%+ nos 180 dias antes que seguiam no clube, menos a mediana da posição: G 0, D 2, M 2, F 1).
  Ganho de AUC no teste (bootstrap 500): concorrência +0,005 [−0,002; 0,012]; nível −0,003; força −0,001; os três +0,001. Modelo final = inicial + concorrência: AUC 0,670, décimos 52% x 9%. Concorrência tem efeito bruto claro, mas correlaciona −0,27 com minutos antes (clube cheio contrata reserva). Fator de nível foi estimado com trocas 2022–2026 (inclui o teste): registrado como cuidado.
- 19/12 (cont.): posição fina pelo grid no Passo 11 (seção 7c). `api_contratacoes_mercado.py` agora importa `funcoes_por_jogo` do `api_perfis.py` (depois da correção dos lados) e grava `funcao` (dos jogos antes da chegada em 80% dos casos) e `concorrentes_funcao`. Sucesso por função: goleiro 42%, zagueiro 40%, lateral 38%, volante 34%, meia 29%, ponta 26%, centroavante 23%. No modelo: AUC 0,670 em todas as versões (ganho 0,000 [−0,008; 0,009]). Conclusão: teto ~0,67 com dados públicos de antes da chegada.
- 19/12 (cont.): lesões antes da chegada no Passo 11 (seção 7d). A tabela de lesões da API só cobre Série A desde 06/2024 e Europa desde 08/2025 (Série B não tem). Contei só lesão/doença (sem cartões, suspensão, seleção, decisão do técnico...), no período coberto, por 180 dias. Só 275 contratações de 2025 entram. 6+ jogos perdidos: 15% viram titular x 28% da média; "chegou lesionado" 45% (n=20, provável viés de seleção). Validação cruzada 5x40: AUC 0,621 → 0,652 (+0,030; ganhou em 82% das rodadas; faixa [−0,034; +0,095]). Promissor, não confirmado; refazer em 2027 com as chegadas de 2026.
- 19/12 22:10: coleta ampliada da API COMPLETA (55.287 jogos, 47 ligas, 1,9 mi linhas de escalação, 113 mil lesões; Europa/MLS/Turquia/Rússia desde 2022). Passo 11 refeito: 3.666 contratações com 12 meses (32,1% sucesso); 78 lados trocados corrigidos; AUC teste 0,663 (só concorrência 0,658→0,663); décimos 54% x 8%; função fina 0,663–0,665. Lesões: com 432 casos (antes 275) o efeito some (exterior com 6+ jogos perdidos: 39%); ganho −0,003, 49% das rodadas. Conclusão: lesão antes da chegada não é sinal geral. Tabela antiga guardada no scratchpad (contratacoes_mercado_antes_api_completa.parquet).
- 19/12 (noite): prints da aula (Futebol Interativo, "Comparativo de Atletas - EPL + La Liga (mplsoccer)") em referencias/imagens/aula_comparativo_atletas/. Ferramenta interativa no Colab: busca o jogador, escolhe a liga de referência, os minutos mínimos, a mesma posição e as métricas; botão gera um radar (jogador x média da referência) + distribuição (kernel) de cada métrica com o percentil + faixa de cartões. Ideia do Felipe: a mesma apresentação para os GÊMEOS (escolher o jogador → ver os gêmeos com esses detalhes). Aguardando mais prints. Usar só como exemplo (código do professor). Precisaria de ipywidgets e mplsoccer (não instalados; pedir permissão para instalar).
- 19/12 (noite): Passo 11 seção 7e, encaixe de estilo (scripts/api_encaixe_estilo.py → dados/tratados/contratacoes_encaixe.parquet). Perfil por 90 de 16 métricas do contratado (365 dias antes, 450+ min) x titulares da mesma função pelo grid no clube (180 dias antes). Cobertura 42% (encaixe) e 59% (nota x titulares). Resultado: encaixe plano (34–36%, pico isolado 44%); distância 42%→33% explicada por minutos; nota x titulares 24%→42% mas correlação 0,71 com a nota própria. AUC 0,663 → 0,664 (+0,001; IC [−0,000; 0,002]). Conclusão: com métricas de evento o encaixe não prevê; gêmeos ficam como ferramenta de BUSCA, não de previsão.
- 19/12 (noite): Passo 12, ferramenta de gêmeos para o scout (pedido do Felipe: "não quero prever se vai ser titular, apenas as características iguais para passar para a equipe de scout"). mplsoccer 1.8.2 instalado no env Anaconda `machine_learning` (wheel baixada pelo Python do sistema e instalada offline, sem dependências novas; ipywidgets 8.1.3 já estava lá). api_perfis.py refeito com a API completa (89.745 jogador-temporadas, antes 35.382). scripts/montar_base_gemeos.py → dados/tratados/gemeos_base.parquet (43.648 linhas, 70% com nível ajustado). notebooks/src/gemeos.py: busca, filtros, lista com "parecido (%)" e maiores diferenças, radar + curvas + cartões, salvar CSV/PNG em relatorios/gemeos/. executar_notebooks.py agora usa o kernel gravado em cada notebook (Passo 12 = machine_learning). PENDENTE: Passos 08, 09 e 10 ainda mostram saídas da base de perfis antiga; os fatores de liga (Passo 09) foram estimados antes da coleta completa.
- 20/12: fatores de liga (Passo 09) refeitos com a base de perfis completa (89,7 mil jogador-temporadas): 3.113 trocas de liga (antes 617), 27 ligas (antes 19; entraram Turquia, México, MLS, Rússia, Grécia, Japão, Peru, Ucrânia). Ajuste validado agora em 10 de 17 métricas (antes 7: entraram dribles tentados, faltas cometidas e desarmes). Ordem no topo: Premier −0,24, La Liga −0,15, Itália −0,13, Bundesliga −0,10, França −0,05. Holanda saiu abaixo da Série A (+0,12, junto da Série B): anotado como possível inflação da nota da API.
- 20/12: base de gêmeos remontada (nível ajustado em 100%, antes 70%); Passos 08, 09, 10 e 12 refeitos. Passo 10 mudou: zagueiro passou de "sem padrão" (53%) para padrão fraco (37%); lateral-direito 11% (antes 6%); Vitinho 4º de 151; Lorenzo 91º de 134; validação Cruzeiro 2026 mediana 38%. Busca de zagueiro continua um a um. Cópias anteriores no scratchpad (*_antes*).
- 20/12: Passo 11 refeito com os fatores novos: números praticamente iguais (AUC 0,663; ganhos de nível, lesões e encaixe continuam ~0). Só a tabela cruzada do encaixe mudou 1 ponto (28% x 41%).
- 20/12: Passo 13 — relatório do jogador sem dados de evento (src/relatorio_sem_eventos.py, kernel machine_learning). Regras conferidas: gol contra = time do evento é o beneficiado (placar refeito bate 99,8%; a regra inversa dá 92%); subst na API = player_id sai, assist_id entra (98% dos assist_id eram reservas); disputa de pênaltis = gols do minuto 120+ em jogos com status PEN, retirados. Minutos calculados = API (mediana 0). Base: a API tem Copinha 2024-2026, sub-20 e sub-17 só com súmula de gols (sem escalação, quase sem assistência): relatório em contagem, sem por 90. CORREÇÃO (20/12, mesma data): a coleta do ogol da Copinha TEM o minuto de cada gol no texto da escalação (minuto sem marca = gol; '7' entrou, '8' saiu, '(g.c.)' gol contra, '(pen.)' pênalti). Bate com o placar em 93-95% dos jogos de 2018-2020 e 82-85% de 2022-2026 com o leitor atual (gol contra e pênalti colado ainda mal lidos). Texto do Passo 02 da StatsBomb voltou a dizer 'sim, também na Copinha'.
- 20/12: leitor da escalação do ogol da Copinha consertado no Base_Copinha (assistências = letra B; gol contra e pênalti tratados); gols batem 99,6-100% em 2018-2026. Detalhes no diário de lá.
- 20/12: camada qualitativa — resposta do Caio Freitas (analista de desempenho / auxiliar técnico; não trabalha com mercado). O que ele observa que o número não mostra: comportamento, tomada de decisão, leitura dos espaços disponíveis, entendimento das vantagens. Na preleção descreve o jogador por características positivas e características a explorar. Uso: (1) ficha qualitativa do scout para a lista 2027 (os 4 itens em escala 1-5 + forte/a explorar), preenchida no vídeo, separada da nota do modelo; (2) nos relatórios, bloco automático 'pontos fortes' (percentis altos) e 'a explorar' (percentis baixos); (3) medidas aproximadas só onde há dado de evento (StatsBomb 360: passe para o espaço, superioridade perto da bola); na base não há como medir, só a ficha.
- 21/12: publicação no GitHub decidida (Felipe): fora ficam prints de aula/Simonetti (referencias/imagens), tratados da API e contratacoes_mercado.csv, notas de lesões/condições/observações/conferências e planilhas pessoais (.gitignore).
- 21/12: Passo 13: exemplo da base sem nome (rotulo='Atacante da base (sub-20)', parceiros = 'companheiro'), mesmo cuidado da Copinha com menores. Fora do GitHub também: Passo 04 (saídas com dados do Simonetti), estilo_*.xlsx, metricas_jogadores.xlsx e ritmo_jogadores.* (abas de lesões/observações).

## 21/12/2026: Power BI do scouting

- Relatório do Power BI com 4 páginas: Gêmeos, Gêmeo lado a lado, Comparar dois jogadores e Relatório do jogador. Montado por arquivos (PBIP: modelo TMDL + páginas PBIR) com `scripts/powerbi_gerar.py`; tabelas em `powerbi/dados/` por `scripts/powerbi_dados.py`.
- Alvos: 625 jogadores da Série A e B 2026 com 900+ min, 30 gêmeos cada (mesma busca do Passo 12). A página 3 aceita qualquer par de 2025-2026 (10,8 mil jogador-temporadas).
- O radar e as curvas do Passo 12 vêm de um visual de Python. O Python que o Power BI usa não tem o `mplsoccer`, então o visual chama o ambiente `machine_learning` (`scripts/powerbi_figura.py`) e mostra a imagem. O Power BI pede "Habilitar visuais de script" ao abrir.
- Erros no caminho: o visual de Python precisa do tipo `pythonVisual` (`scriptVisual` é o de R); as listas A e B da página 3 são tabelas soltas, então os escolhidos entram por medida (SELECTEDVALUE), não por coluna.
- `powerbi/` fica fora do GitHub (dados da API); só os prints em `relatorios/imagens/powerbi_*`.


## 22/12/2026: comparador por jogador e correção da lacuna da API

- **Comparador (Passo 14 e página 3 do Power BI):** cada jogador aparece uma vez, com todas as temporadas de liga de 2018 a 2026 somadas; o filtro de temporada é opcional e separado para cada um. Base: `scripts/montar_base_jogadores.py`.
- **Erro encontrado:** na Série A a API não tem passes certos antes de setembro de 2020 nem duelos de agosto a dezembro de 2019. O campo vazio virava zero e puxava a régua para baixo (a % de passes certos saía uns 11 pontos alta).
- **Correção na origem** (`scripts/api_medidas.py`): se ninguém em campo tem a métrica naquele jogo, o jogo não conta para ela; com menos de 50% dos minutos medidos, a métrica fica vazia.
- **Refeito com a base corrigida:** perfis, nível das ligas (9 de 17 métricas com desconto; desarmes saiu), gêmeos, encaixe de estilo, Passos 08 a 12 e 14, e as tabelas do Power BI.
- **O que mudou nas conclusões:** lateral-esquerdo (36% → 41%) e zagueiro (37% → 41%) passam a "sem padrão claro"; a mediana dos jogadores do Cruzeiro vai de 38,5% para 34%; Lorenzo de 91º para 84º de 134. Continuam: lateral-direito com padrão claro (12%) e Vitinho em 4º de 151. No Passo 11, AUC igual.
- A régua é a Série A de 2018 a 2026; os textos diziam 2022 a 2026.
