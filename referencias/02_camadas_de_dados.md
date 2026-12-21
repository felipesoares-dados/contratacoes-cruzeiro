# Camadas de dados — anotação da aula (18/12/2026)

Imagem: `referencias/imagens/aula_camadas_de_dados.png` (slide de aula do curso de ciência de dados aplicada ao futebol, Futebol Interativo). Uso só de estudo; não republicar.

## O que o slide mostra

Três jeitos de organizar os dados de um clube em camadas. Os "servidores" são os fornecedores de dados: **StatsBomb** (eventos), **SkillCorner** (rastreamento/físico) e **Scoutastic** (plataforma de scouting).

| Camada | 1. Por servidores | 2. Por nível e servidores | 3. Por nível de consumo e servidores |
|---|---|---|---|
| 1ª | Dados brutos (StatsBomb · SkillCorner · Scoutastic) | Dados brutos | Dados brutos |
| 2ª | Limpeza dos dados, 1 por servidor | Limpeza dos dados, 1 por servidor | Limpeza dos dados, 1 por servidor |
| 3ª | Informações, 1 por servidor | Jogadores, 1 por servidor | **Pronto para consumo** |
| 4ª | Jogo, 1 por servidor | Times, 1 por servidor | — |
| 5ª | Temporada, 1 por servidor | Informações, 1 por servidor | — |

Leitura:
- **Opção 1** organiza por *granularidade do evento*: informação → jogo → temporada. Cada fornecedor tem sua pilha inteira.
- **Opção 2** organiza por *entidade*: jogadores → times → informações. Ainda uma pilha por fornecedor.
- **Opção 3** é a mais enxuta: bruto → limpo → **pronto para consumo**. É o padrão "medalhão" (bronze → prata → ouro). A última camada é feita para quem usa (analista, comissão, painel), não para quem coleta.
- Ponto comum às três: **as duas primeiras camadas são sempre separadas por fornecedor**. Nunca se mistura fonte antes de limpar.

## Paralelo com este projeto

Nossos "servidores" são: **ogol**, **API-Football**, **prints do Simonetti** (transcritos à mão), **imprensa/manuais** (lesões, saúde, veredito do Felipe) e **balanços da SAF**.

| Camada (opção 3) | Hoje no projeto | Situação |
|---|---|---|
| 1. Dados brutos | `dados/brutos/` (ogol_*, copinha, partidas, api_football, balancos) e `dados/api_football/` | Existe, mas o ogol está em arquivos soltos e não numa subpasta própria |
| 2. Limpeza (1 por fonte) | Feita dentro de cada script de cálculo (`calcular_*.py`) | **Não existe como camada salva** |
| 3. Pronto para consumo | `relatorios/*.csv` e `*.xlsx` (métricas, retrato do ideal, base, alvos) | Existe, mas mistura análise com tabela de consumo |

O que isso sugere para a reorganização (fazer **depois** que as coletas da Copinha e da API terminarem, para não quebrar nada em andamento):
1. `dados/brutos/<fonte>/`: uma pasta por fonte (ogol, api_football, simonetti, manuais, balancos).
2. `dados/limpos/<fonte>/`: uma tabela limpa por fonte, em parquet. Nomes de jogador e clube padronizados, datas em formato único, minutos numéricos.
3. `dados/consumo/`: as tabelas que os modelos e o painel leem. Por exemplo `jogador_temporada`, `jogador_jogo`, `time_jogo`, `alvos`. É aqui que as fontes se juntam, por um **id de jogador comum** (ligação ogol ↔ API-Football).

Ganho para o portfólio: mostra que o projeto segue a arquitetura que os clubes usam. Também prepara a chegada de dados pagos tipo StatsBomb/SkillCorner, que entrariam como mais um "servidor" sem mexer nas camadas de cima.
