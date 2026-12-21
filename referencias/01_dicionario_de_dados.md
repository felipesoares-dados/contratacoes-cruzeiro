# Dicionário de dados

Convenções:
- Os CSVs de `relatorios/` usam **`;` como separador e vírgula decimal**, para abrir direto no Excel brasileiro. Leia com `src.auxiliares.ler()`.
- Os CSVs de `dados/brutos/` usam vírgula como separador e ponto decimal.
- **"Janela"** = período em que o jogador esteve no Cruzeiro, a partir de 29/04/2024 (início da gestão Pedrinho). Jogos em que estava emprestado ficam de fora.
- **"Por 90"** = total ÷ minutos × 90. Só é calculado com 450 minutos ou mais; abaixo disso, fica vazio.

## Tabelas de resultado (`relatorios/`)

| Arquivo | Uma linha por | Principais colunas | Quem gera |
|---|---|---|---|
| `contratacoes_cruzeiro_pedrinho.csv` | contratação do profissional (34) | Chegada, Janela, Posição, Idade na chegada, Veio de, Tipo (compra/empréstimo/livre), Valor pago (M €), Jogos por ano, **Seu veredito**, Sua observação | `montar_lista.py` (não rodar de novo: apaga os vereditos) |
| `metricas_jogadores.csv` | contratação | % dos minutos possíveis, % titular, nota média ogol, gols por 90, pontos/jogo com e sem ele, indisponibilidade, papel, uso por técnico, números de antes da chegada, resultado financeiro | `calcular_metricas.py`, `calcular_valor.py` |
| `ritmo_jogadores.csv` | contratação | ritmo recente x habitual (% dos minutos, nota), tendência, curva por faixa de meses (1–3, 4–6, 7–12, 13+), dias até estrear / ser titular / ter titularidade firme / tirar nota 7+ | `calcular_ritmo.py` |
| `base_metricas.csv` | contratado ou formado na base | jogos e minutos no sub-17/sub-20/Copinha, degrau alcançado (relacionado → estreia → titular), dias até a 1ª relação e à estreia, valor de mercado | `calcular_base.py` |
| `base_historica_hoje.csv` | jogador da base 2018–2026 (461) | clube hoje, país, **Mercado** (Série A 2026 / Europa forte / outros…), jogos na temporada mais recente, seleção de base (categorias e jogos), seleção principal | `classificar_base_historico.py` |
| `ritmo_base.csv` | jovem da base | ritmo e tendência dos minutos na base | `calcular_ritmo_base.py` |
| `metricas_por_tecnico.csv`, `tecnicos_periodos.csv` | jogador × técnico / técnico | uso de cada jogador por técnico; datas de cada técnico | `ogol_tecnicos.py`, `calcular_metricas.py` |
| `estilo_laterais_artur.xlsx`, `estilo_zagueiros_artur.xlsx` | jogador de referência ou alvo | indicadores por 90 e percentis (conferidos com o Simonetti Stats) | `estilo_laterais.py`, `estilo_zagueiros.py` |
| `saf_*.csv` | ano / veredito | receita, resultado, dívida, compras e vendas da SAF (balanços oficiais) | `analisar_saf.py` |

## Registros manuais (`dados/manuais/`)

| Arquivo | Conteúdo | Origem |
|---|---|---|
| `condicoes_adversas.csv` | lesão ou condição de cada jogador: tipo, se afastou ou só limitou, início e fim, fonte, status | imprensa, conferida |
| `lesoes_imprensa.csv` | confirmação na imprensa das ausências longas | imprensa |
| `observacoes_qualitativas.csv` | observações do avaliador (falhas, adaptação, contexto) | Felipe |
| `base_sucessos.csv`, `base_grupos.csv`, `base_contratados.csv` | lista de sucessos da base e grupos de comparação | Felipe + imprensa |
| `alvos_futuros.csv` | alvos citados pela imprensa para 2027 | imprensa |
| `saf_financeiro.csv`, `saf_compras_2024.csv` | números dos balanços | demonstrações financeiras |
| `simonetti_*.csv` | transcrição de prints do Simonetti Stats | **só conferência; não vai ao repositório público** |

## Dados coletados (`dados/brutos/` e `dados/api_football/`)

| Pasta / arquivo | Conteúdo | Fonte |
|---|---|---|
| `ogol_jogos_todos.csv`, `ogol_jogos/` | jogo a jogo de cada contratado: minutos, titular, entrou/saiu, nota, gols, cartões | ogol |
| `ogol_jogos_base_todos.csv` | jogo a jogo dos jovens da base (sub-17, sub-20, Copinha e profissional) | ogol |
| `historico/perfis_cache.jsonl` | perfil e carreira dos 461 jogadores da base 2018–2026 | ogol |
| `selecoes/equipes_jogadores.csv` | passagens por seleção (base e principal) de 641 jogadores | ogol |
| `ogol_artur/` | jogos do Artur Jorge em Braga, Botafogo, Al-Rayyan e Cruzeiro; elenco e uso de cada jogador | ogol |
| `partidas/estatisticas_partidas.csv` | cerca de 47 estatísticas de time por jogo (xG, posse, passes, duelos…) em 369 jogos | ogol |
| `copinha/` | jogos das fases finais 2018–2023, escalações, perfis e carreiras | ogol |
| `api_football/*.parquet` | partidas, jogadores por partida, totais por temporada, lesões, transferências | API-Football (uso próprio) |
