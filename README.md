# Scouting com dados no futebol brasileiro: perfil de contratação (Cruzeiro profissional)

Projeto de ciência de dados sobre **como um clube escolhe jogadores**, com o Cruzeiro (gestão Pedrinho, desde 29/04/2024) como laboratório.
**Pergunta de mercado:** dado o modelo de jogo de um técnico (Artur Jorge), quais jogadores do mercado se encaixam em cada posição?

| Frente | Situação (22/12/2026) |
|---|---|
| **Scouting por perfil** | Perfil do técnico pronto; API-Football completa (47 ligas, 52 mil jogos, 2018–2026) |
| **Contratações da gestão Pedrinho** | Vereditos, ritmo, adaptação e teste honesto de machine learning prontos |
| **Contratações de toda a Série A e B** | 3,7 mil contratações com regra objetiva de sucesso; modelo validado no tempo (AUC 0,66) |

> **Projetos irmãos:** a base (sub-20 e abaixo), a Copinha e a lista de observação 2027 ficam em [base-copinha](https://github.com/felipesoares-dados/base-copinha). Os métodos testados em dados de evento (xA, modelo de jogo, ranking por posição) ficam em [statsbomb-analise](https://github.com/felipesoares-dados/statsbomb-analise).

> Cada número abaixo tem o notebook que o reproduz.

## Painel do Cruzeiro

**[Painel interativo](https://felipesoares-dados.github.io/contratacoes-cruzeiro/painel/)**, em linguagem simples. Abre direto no navegador.

| Aba | O que dá para fazer |
|---|---|
| Comparar dois jogadores | Escolher dois entre 1.126 e ver o gráfico de área, com filtro de temporada |
| Análise de um jogador | Ver gols, posição, parcerias e jogos de cada um dos 80 que atuaram de 2024 a 2026 |
| Quem joga parecido | Ver os 30 mais parecidos com cada um de 15 jogadores do elenco |
| O que o Artur Jorge procura | Ver o que acompanha a escalação dele e quem combina com a defesa |
| Contratações | Ver as 34 chegadas desde abril de 2024 e o que indica quem vira titular |

Uso gratuito e de estudo, sem ligação com o clube. Dados da API-Football e do ogol; a base completa não é republicada.

## Resultados até agora

**Scouting por perfil com a API-Football** ([Passo_08](notebooks/Passo_08_scouting_por_perfil_api.ipynb))
- 1,24 milhão de linhas jogador-partida tratadas (sem minutos, sem cadastro, duplicados, vazio = 0) viram 90 mil perfis por temporada; 35 mil com 900+ minutos (52 mil jogos disputados, 48 competições).
- Função tática tirada do grid da escalação (97% dos titulares): 7 funções, mais finas que a posição da API.
- **Teste:** o perfil de 17 métricas reconhece o mesmo jogador no ano seguinte: mediana na posição 4,0% da fila (sorteio = 50%); 54% caem entre os 5% mais parecidos (10,4 mil jogadores testados).
- Métricas de volume (dribles tentados e passes 0,89) são estáveis entre anos; gols (0,63), nota (0,50) e assistências (0,47) oscilam.
- Gêmeos de jogadores do Botafogo 2024 do Artur (até 25 anos, Brasil e América do Sul, 2025–2026).

![Estabilidade das métricas](relatorios/imagens/api_estabilidade_metricas.png)

**Nível das ligas** ([Passo_09](notebooks/Passo_09_nivel_das_ligas.ipynb))
- 3.113 trocas de liga (2.114 jogadores, mesma função, temporadas vizinhas) põem 26 ligas na mesma régua, com a Série A como referência.
- Mesmo jogador, nota em relação à Série A: Premier −0,24; La Liga −0,15; Itália −0,13; Bundesliga −0,10; França −0,05; Portugal +0,01; Turquia +0,03; Argentina, México e Arábia +0,05; MLS +0,09; Série B +0,12; Colômbia +0,15; Equador +0,19; Chile +0,20; Peru +0,22.
- O ajuste só entra onde melhora a previsão fora da amostra (9 de 17 métricas: driblado −11,1% de erro, duelos −11,0%, nota −10,8%, % de passe certo −7,8%…).
- Gêmeos com nível ajustado: percentil contra toda a Série A 2018–2026 na mesma função.

![Força das ligas](relatorios/imagens/nivel_forca_ligas.png)

**Perfil do técnico** ([Passo_06](notebooks/Passo_06_setores_do_artur_jorge.ipynb); o Passo_04 usa dados do Simonetti Stats e não é publicado)
- Em Braga, Botafogo, Al-Rayyan e Cruzeiro (245 jogos), a nota do jogador acompanha o uso que o Artur faz dele em todos os setores (Spearman +0,58 a +0,77). Altura, nacionalidade e pé dominante não pesam.
- A preferência por idade **muda conforme o elenco**: no ataque, mais velhos no Braga 22/23 (+0,85) e mais jovens no Cruzeiro 2026 (−0,48). Ou seja, ele se adapta ao elenco que encontra.

![O que acompanha o uso pelo Artur Jorge](relatorios/imagens/artur_setores.png)

**Contratações de toda a Série A e B** ([Passo_11](notebooks/Passo_11_contratacoes_do_mercado_serie_a_b.ipynb))
- 3.666 contratações (2018–2025) de clubes da Série A e B, montadas das escalações da API. **Sucesso** = titular em 40%+ dos jogos do clube nos 12 meses seguintes.
- A regra bate com o veredito do avaliador no Cruzeiro: nenhum Fracasso vira "sucesso" e nenhum Sucesso vira "fracasso" (os Meio-termos se dividem).
- **Erro da API achado e corrigido:** 78 lados de jogo com os times trocados criavam centenas de contratações falsas de 1 jogo.
- **Validação no tempo** (treino 2018–2023, teste 2024–2025): AUC **0,66** contra 0,59 da melhor variável sozinha; os 10% mais indicados viram titular 54% das vezes, os 10% menos indicados 8%. Nenhum de 200 modelos com rótulos sorteados chega ao real.
- Pesam: idade (veterano contratado chega para jogar), minutos e titularidade antes, vir da Série A, chegar no começo da temporada; atacante, quem sobe da Série B e quem chega a uma posição cheia de titulares viram titular menos.
- **Três sinais testados um a um:** concorrência na posição +0,005 de AUC (intervalo encosta no zero), nível da liga de origem e força do clube de destino nada. Clube cheio na posição contrata quem já era reserva, e o modelo já via isso.
- **Posição fina pelo grid** (7 funções): descreve bem (zagueiro 40% e goleiro 42% viram titular; centroavante 23%, ponta 26%), mas não melhora a previsão. Com dados públicos de antes da chegada, o teto fica perto de AUC 0,66.
- **Lesões antes da chegada:** com 275 casos (só 2025, Série A) parecia haver sinal (+0,03 de AUC); com a coleta completa (432 casos) o efeito sumiu. Não é sinal geral, e o "promissor" com amostra pequena não entrou no modelo.
- **Encaixe de estilo com o clube** (`scripts/api_encaixe_estilo.py`): jogar parecido com os titulares da função no clube não prevê quem vira titular; chegar com nota melhor que eles (24% → 44%) é quase só a nota própria. Ganho no modelo: zero. As métricas de evento não captam o que faz o técnico escolher.

![Teste 2024-2025 por décimo](relatorios/imagens/mercado_decimos.png)

**Teste honesto de machine learning nas contratações** ([Passo_05](notebooks/Passo_05_da_para_fazer_machine_learning.ipynb))
- Com 25 contratações avaliadas (5 sucessos), o modelo **não encontra sinal**: em 5 partes repetidas 200 vezes o AUC fica entre 0,33 e 0,53; no teste de permutação, 64% dos rótulos sorteados vão tão bem quanto os reais.
- O AUC de 0,31 do leave-one-out é um **artefato do método** (tirar um sucesso muda a proporção do treino): com rótulos sorteados ele também fica abaixo de 0,5 (média 0,39).
- O "retrato" do Sucesso (compra, até 24 anos, brasileiro) acerta 3 de 7, mas foi tirado desses mesmos jogadores: o teste real são os "Ainda cedo".
- Conclusão: uma amostra de um clube só não basta. Por isso o projeto passou para o **mercado inteiro** (scouting por perfil) e, na base, para **vários clubes e anos** (projeto `Base_Copinha`).

### Gêmeos para as posições do Cruzeiro ([Passo_10](notebooks/Passo_10_gemeos_posicoes_do_cruzeiro.ipynb), `relatorios/gemeos_cruzeiro.xlsx`)

Para lateral-direito, lateral-esquerdo e zagueiro, o perfil do Artur Jorge é a média (por minutos) dos jogadores que ele usou na posição em Braga, Botafogo e Cruzeiro, com o nível da liga ajustado (Passo 09). Antes de buscar gêmeos, testei se o padrão existe: as referências do lateral-direito ficam bem mais perto do perfil do que um lateral qualquer da Série A (só 12% da Série A fica mais perto); lateral-esquerdo e zagueiro não têm padrão claro (41% nos dois; acaso = 50%). Para zagueiro a busca é um a um, por zagueiro do elenco. O alvo Vitinho fica em 4º de 151 laterais-direitos; o Lorenzo, depois do desconto da Série B, em 84º de 134 laterais-esquerdos. Fora da amostra, o perfil feito só com Braga e Botafogo põe os jogadores que ele escalou no Cruzeiro 2026 na mediana de 34% do ranking da Série A (acaso = 50%): melhor que o acaso, sem folga.

![Padrão por posição](relatorios/imagens/gemeos_padrao_por_posicao.png)
![Laterais: parecido x nota](relatorios/imagens/gemeos_laterais_mapa.png)

### Relatório do jogador sem dados de evento ([Passo_13](notebooks/Passo_13_relatorio_sem_dados_de_evento.ipynb))

Sem coordenadas, o que a API-Football permite mostrar sem inventar dado: **onde é escalado** (casa na formação pelo grid), **quando participa dos gols** (faixa de minuto, por 90 jogados), **com o time perdendo, empatando ou ganhando** (placar refeito gol a gol + entrada e saída de campo), **parcerias de gol** e **jogo a jogo** (nota). Conferido: o placar refeito bate com o final em 99,8% dos 46,9 mil jogos com gol; minutos e gols do Kaio Jorge batem com a API (45 gols, 14 assistências). Na base (Copinha 2024-2026, sub-20, sub-17) a API só traz os gols da súmula: o relatório mostra quando e com que placar ele marca, em contagem. Painel com busca (30 mil jogadores), kernel `machine_learning`.

![Relatório sem dados de evento: Kaio Jorge 2025-2026](relatorios/imagens/relatorio_sem_eventos_exemplo.png)

### Comparar dois jogadores pelo nome ([Passo_14](notebooks/Passo_14_comparar_dois_jogadores.ipynb))

Cada jogador aparece uma vez, com **todas as temporadas de liga de 2018 a 2026 somadas** (média ponderada pelos minutos), e um filtro de temporada opcional para cada um. Saem um gráfico em que mais à direita é sempre melhor, o gráfico de área e a tabela com o valor e a % de campanhas da função que cada um supera na Série A 2018-2026, com o nível da liga descontado (kernel `machine_learning`).
- Base: `scripts/montar_base_jogadores.py` → 58,3 mil temporadas de 17,1 mil jogadores de linha com 450+ minutos somados. Copas ficam de fora.
- Lacunas da API tratadas como "sem dado", não como zero: na Série A não há passes certos antes de setembro/2020 nem duelos de agosto a dezembro/2019.

### Ferramenta de gêmeos para o scout ([Passo_12](notebooks/Passo_12_ferramenta_de_gemeos.ipynb))

`notebooks/Passo_12_ferramenta_de_gemeos.ipynb` (kernel `machine_learning`, com `ipywidgets` e `mplsoccer`). Busca o jogador, filtra (posição, temporadas, minutos, idade, países, métricas) e lista os gêmeos com o "parecido (%)" e as maiores diferenças; gera radar + curvas de distribuição + cartões e salva CSV e PNG em `relatorios/gemeos/` para a equipe de scout.
- Base: `scripts/montar_base_gemeos.py` → 43,6 mil jogador-temporadas de 16,4 mil jogadores (jogadores de linha, 450+ min), 17 métricas por 90 com o nível da liga descontado e percentil contra a Série A 2018-2026 na mesma função.
- Mostra características parecidas; **não prevê** desempenho (o Passo 11, seção 7e, mostrou que estilo parecido não prevê quem vira titular).
- Inspirada no "Comparativo de Atletas" da aula (Futebol Interativo), usada só como exemplo.

![Exemplo da ferramenta](relatorios/imagens/gemeos_ferramenta_exemplo.png)

### Power BI: gêmeos, comparação e relatório (só os prints)

O mesmo conteúdo dos Passos 12 e 13 num relatório do Power BI, para explorar sem abrir notebook. O projeto (PBIP) e as tabelas ficam locais, porque usam os dados da API-Football; aqui vão só os prints e os scripts que montam tudo:
`scripts/powerbi_dados.py` (tabelas em CSV, kernel `machine_learning`), `scripts/powerbi_gerar.py` (modelo TMDL + páginas PBIR) e `scripts/powerbi_figura.py` (o radar com as curvas do Passo 12, desenhado por um visual de Python).

| Página | O que mostra |
|---|---|
| 1. Gêmeos | escolhe um jogador da Série A ou B 2026 (900+ min) e lista os 30 mais parecidos do mundo, com filtro por país e nível da liga; barras métrica a métrica |
| 2. Gêmeo lado a lado | radar de percentis + curva de cada métrica na Série A, escolhido (azul) x gêmeo (laranja) |
| 3. Comparar dois jogadores | quaisquer dois jogadores de linha pelo nome, com todas as temporadas de 2018 a 2026 somadas e filtro de temporada opcional para cada um |
| 4. Relatório do jogador | jogos, gols, quando participa, placar no momento do lance, parcerias e nota jogo a jogo |

![Power BI: gêmeos](relatorios/imagens/powerbi_1_gemeos.png)
![Power BI: gêmeo lado a lado](relatorios/imagens/powerbi_2_gemeo_lado_a_lado.png)
![Power BI: comparar dois jogadores](relatorios/imagens/powerbi_3_comparar_dois_jogadores.png)
![Power BI: relatório do jogador](relatorios/imagens/powerbi_4_relatorio_jogador.png)

## Método

1. **Coleta** só de fontes que permitem: ogol (páginas públicas, respeitando o robots.txt e com pausa de 3 s) e API-Football (plano pago, uso próprio). Sofascore e Simonetti Stats servem apenas para **conferir** resultados, por prints, sem coleta automática.
2. **Métricas por 90 minutos e percentis por posição**: tempo de adaptação, ritmo (tendência jogo a jogo), disponibilidade (lesões), uso pelo técnico.
3. **Similaridade** (correlação de Spearman entre perfis) para achar "gêmeos" de jogadores que o técnico usa.
4. **Validação**: o modelo, rodando só com dados **anteriores** à contratação, colocaria no topo quem o técnico de fato pediu?
5. **Camada qualitativa**: observações do avaliador (lesão que limita sem afastar, adaptação, falhas que a nota não mostra) registradas em tabela, com fonte e data.

## Estrutura

```
├── README.md                 <- este arquivo (visão de portfólio)
├── requirements.txt          <- dependências (notebooks e coletores)
├── dados/                    <- fora do repositório público (ver .gitignore)
│   ├── brutos/               <- coletas (ogol, partidas, seleções dos contratados)
│   ├── api_football/         <- tabelas em parquet da API-Football (licença de uso próprio)
│   └── manuais/              <- registros feitos à mão: vereditos, lesões pela imprensa, observações
├── notebooks/
│   ├── Passo_01 ... Passo_14 <- análises numeradas (gerados por scripts/construir_notebooks.py)
│   └── src/                  <- código compartilhado: config (caminhos, cores), auxiliares (leitura), graficos
├── referencias/
│   ├── 01_dicionario_de_dados.md
│   └── diario_do_projeto.md  <- histórico de decisões, correções e pendências
├── painel/                   <- painel do Cruzeiro (index.html abre no navegador)
├── powerbi/                  <- projeto do Power BI e tabelas (local, fora do repositório; ver os prints no README)
├── relatorios/               <- tabelas e planilhas de resultado; imagens/ com as figuras do README
└── scripts/                  <- coleta (ogol_*.py, api_football_*.py) e cálculo (calcular_*.py, estilo_*.py); painel_*.py monta o painel
```

| Notebook | Frente | O que mostra |
|---|---|---|
| Passo_01 | ambas | dados e cobertura |
| Passo_02 | contratações | contratações x veredito do avaliador |
| Passo_03 | contratações | ritmo e tempo de adaptação |
| Passo_04 | scouting | estilo de laterais e zagueiros do Artur Jorge (**não publicado**: usa dados transcritos de prints do Simonetti Stats, que servem só para conferência) |
| Passo_05 | contratações | 10 etapas: nulos do valor pago, outliers, Mann-Whitney, armadilha do leave-one-out, permutação |
| Passo_06 | scouting | o que pesa no uso de cada setor do campo |
| Passo_07 | contratações | os contratados já tinham passado por seleção? |
| Passo_08 | scouting | Scouting por perfil (API): tratamento, função pelo grid, 17 métricas, teste de reconhecimento, estabilidade e gêmeos |
| Passo_09 | scouting | Nível das ligas pelas trocas de liga: modelo x sem ajuste, viés de seleção, força das ligas, gêmeos com nível ajustado |
| Passo_10 | scouting | Gêmeos para lateral-direito, lateral-esquerdo e zagueiro: o Artur tem padrão por posição? validação fora da amostra, alvos da imprensa, zagueiros um a um |
| Passo_11 | contratações | Contratações de toda a Série A e B: regra objetiva x veredito, nulos como informação, modelo x regras simples, permutação, chegadas de 2026 |
| Passo_12 | ferramenta | Ferramenta de gêmeos para o scout: busca, filtros, lista com "parecido (%)", radar + curvas + cartões, salva CSV e PNG (kernel `machine_learning`) |
| Passo_13 | ferramenta | Relatório do jogador sem dados de evento: onde é escalado, gols por minuto e por placar, parcerias, jogo a jogo; base só com a súmula (kernel `machine_learning`) |
| Passo_14 | ferramenta | Comparar dois jogadores escolhidos pelo nome: gráfico de pontos, gráfico de área e tabela (kernel `machine_learning`) |

Numeração refeita em 19/12/2026 (antes: 05→04, 06→05, 07→06, 08→07, 10→08, 11→09, 12→10; os antigos 04, 08-base e 09 foram para o `Base_Copinha`).

## Como rodar

```powershell
pip install -r requirements.txt
python -X utf8 scripts\construir_notebooks.py          # recria os notebooks
python -X utf8 -E scripts\executar_notebooks.py        # executa e salva as saídas
```

As coletas ficam em `scripts\` e são incrementais (podem ser interrompidas e retomadas):
`ogol_partidas.py coletar`, `api_football_base.py vigiar`; depois `api_contratacoes_mercado.py` refaz a tabela de contratações (pede a chave própria em um arquivo fora do projeto).

## Limites conhecidos

- A amostra de contratações de um clube só é pequena (25 avaliadas). Por isso o Passo 11 usa o mercado (3,7 mil), com a regra objetiva "virou titular", que não vê custo nem desempenho.
- O veredito de sucesso das contratações é do avaliador (torcedor e analista). Está registrado e é separado dos números.

Autor: Felipe (estudos de ciência de dados).
