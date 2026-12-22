"""Gera os notebooks de andamento do projeto (pasta notebooks\\). ATENÇÃO: recria os arquivos; se editar um à mão, salve com outro nome.

Os notebooks só LEEM os CSVs prontos de relatorios\\ e dados\\ (nada é coletado nem recalculado aqui).
Para executar: Futebol_Preditivo\\.venv\\Scripts\\python.exe -X utf8 -E scripts\\executar_notebooks.py   (usa pandas, seaborn, scikit-learn e jupyter_client desse ambiente)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parents[1] / "notebooks"
PASTA.mkdir(exist_ok=True)


def md(texto: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": texto.strip("\n").splitlines(keepends=True)}


def py(codigo: str) -> dict:
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": codigo.strip("\n").splitlines(keepends=True)}


FILTRO = sys.argv[1:]          # ex.: python scripts\construir_notebooks.py Passo_07  -> recria só esse (os outros mantêm as saídas)


def salvar(nome: str, celulas: list[dict], kernel: str = "python3") -> None:
    if FILTRO and not any(f in nome for f in FILTRO):
        return
    rotulo = "Python 3" if kernel == "python3" else kernel
    nb = {"cells": celulas, "nbformat": 4, "nbformat_minor": 4,
          "metadata": {"kernelspec": {"display_name": rotulo, "language": "python", "name": kernel},
                       "language_info": {"name": "python"}}}
    (PASTA / nome).write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    print("criado", nome)


INICIO = r"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import PercentFormatter

from src.auxiliares import ler                      # CSVs de relatorios\ (; e vírgula decimal)
from src.config import CORES, D, ORDEM, R           # caminhos e cores do projeto (notebooks/src/config.py)
from src.graficos import calor_com_nomes, pontos_com_nomes, salvar_figura
"""

CONTRATACOES = r"""
def contratacoes():
    m = ler("metricas_jogadores.csv")
    r = ler("ritmo_jogadores.csv")
    c = ler("contratacoes_cruzeiro_pedrinho.csv")
    d = (m.merge(r[["Jogador", "Seu veredito", "Tendência", "Meses até estrear", "Meses até titularidade firme",
                    "Ritmo recente: % dos minutos", "Ritmo habitual: % dos minutos", "Diferença (pontos percentuais)"]],
                 on="Jogador", how="left")
           .merge(c[["Jogador", "Idade na chegada", "Nacionalidade", "Veio de", "Janela"]], on="Jogador", how="left"))
    for col in ["% dos minutos quando disponível", "Nota média ogol", "% dos minutos possíveis", "Valor pago (M €)", "Idade na chegada"]:
        d[col] = pd.to_numeric(d[col].astype(str).str.replace(",", "."), errors="coerce")     # colunas com texto misturado chegam como string
    d["Veredito"] = d["Seu veredito"].fillna("Ainda cedo")
    d["Brasileiro"] = d["Nacionalidade"].str.startswith("Brasil")
    d["Compra paga"] = d["Tipo"].eq("Compra")
    return d
"""

# ---------------------------------------------------------------- Passo 01
salvar("Passo_01_dados_e_cobertura.ipynb", [
    md("""
# Passo 01 — Que dados temos, de que período, e até onde dá para confiar?

Projeto: **análise das contratações do Cruzeiro na gestão Pedrinho** (desde 29/04/2024), em três frentes:
1. contratações do time profissional (lista de 34, veredito do Felipe);
2. contratações para a base (49 contratados, comparados com 83 que já estavam);
3. ritmo e estilo: o jogador está melhorando ou piorando, e que tipo de jogador o técnico Artur Jorge usa em cada posição.

Fonte principal: **ogol** (coleta permitida). Simonetti Stats e Sofascore entram só como conferência, por prints que o Felipe envia.
"""),
    py(INICIO),
    md("## Os arquivos que o projeto já tem"),
    py(r"""
def linhas(p):
    with open(p, encoding="utf-8", errors="ignore") as f:
        return sum(1 for _ in f) - 1

arqs = sorted((D / "brutos").glob("*.csv")) + sorted((D / "manuais").glob("*.csv")) + sorted(R.glob("*.csv"))
inv = pd.DataFrame({"arquivo": [str(a.relative_to(D.parent)) for a in arqs],
                    "linhas": [linhas(a) for a in arqs],
                    "KB": [round(a.stat().st_size / 1024) for a in arqs]})
inv
"""),
])

# ---------------------------------------------------------------- Passo 02
salvar("Passo_02_contratacoes_e_veredito.ipynb", [
    md("""
# Passo 02 — As 34 contratações do profissional e o veredito do Felipe

O veredito (Sucesso, Meio-termo, Fracasso, Ainda cedo) é do **Felipe**; os números do ogol servem para descrever cada grupo, não para decidir o veredito.
Com 34 jogadores (5 sucessos) isto é **descrição**, não prova.
"""),
    py(INICIO + CONTRATACOES),
    py(r"""
d = contratacoes()
cont = d.Veredito.value_counts().reindex(ORDEM)
ax = cont.plot.bar(color=[CORES[k] for k in cont.index], figsize=(6, 3.5), rot=0)
for i, v in enumerate(cont):
    ax.text(i, v + 0.15, int(v), ha="center")
ax.set_ylabel("Jogadores"); ax.set_title(f"Veredito do Felipe sobre as {len(d)} contratações")
plt.show()
"""),
    md("## Como cada grupo chegou e como foi usado"),
    py(r"""
res = d.groupby("Veredito").agg(
    jogadores=("Jogador", "count"),
    idade_mediana=("Idade na chegada", "median"),
    brasileiros=("Brasileiro", "mean"),
    compra_paga=("Compra paga", "mean"),
    valor_pago_mediano_M_euros=("Valor pago (M €)", "median"),
    minutos_quando_disponivel=("% dos minutos quando disponível", "median"),
    nota_media=("Nota média ogol", "mean"),
).reindex(ORDEM).round(2)
res
"""),
    md("""
**Legenda:** *brasileiros* e *compra_paga* são a fração do grupo (0,40 = 40%). *minutos_quando_disponivel* é a mediana da fração dos minutos possíveis em que o jogador atuou,
**descontando os períodos de lesão confirmada**. Linhas de 60% ou mais = muito usado; 30% a 60% = rodízio.
"""),
    py(r"""
fig, ax = plt.subplots(figsize=(12, 6))
pontos_com_nomes(ax, d, "Veredito", "% dos minutos quando disponível", ORDEM, CORES)
ax.axhline(.6, ls="--", c="gray", lw=1); ax.axhline(.3, ls=":", c="gray", lw=1)
ax.text(-0.7, .59, "60%: muito usado", ha="left", va="top", fontsize=8, c="gray"); ax.text(-0.7, .29, "30%: rodízio", ha="left", va="top", fontsize=8, c="gray")
ax.yaxis.set_major_formatter(PercentFormatter(1)); ax.set_ylabel("% dos minutos possíveis quando disponível")
ax.set_title("Uso pelo técnico em cada grupo de veredito")
plt.show()
"""),
    py(r"""
fig, ax = plt.subplots(figsize=(9, 5.5))
for k in ORDEM:
    x = d[d.Veredito == k]
    ax.scatter(x["Idade na chegada"], x["% dos minutos quando disponível"], s=80, c=CORES[k], label=f"{k} ({len(x)})", edgecolor="white")
    for _, l in x.iterrows():
        ax.annotate(l.Jogador, (l["Idade na chegada"], l["% dos minutos quando disponível"]), fontsize=7, xytext=(4, 3), textcoords="offset points")
ax.yaxis.set_major_formatter(PercentFormatter(1))
ax.set_xlabel("Idade na chegada (anos)"); ax.set_ylabel("% dos minutos possíveis quando disponível")
ax.set_title("Idade na chegada e uso: cada ponto é um jogador"); ax.legend(title="Veredito")
plt.show()
"""),
    md("## Tipo de negócio, nacionalidade e posição por veredito (contagem de jogadores)"),
    py(r"""
for col in ["Tipo", "Brasileiro", "Grupo"]:
    print(f"\n{col}")
    print(pd.crosstab(d[col], d.Veredito).reindex(columns=ORDEM, fill_value=0).to_string())
"""),
    md("""
**O que olhar aqui:** se os 5 sucessos têm algo em comum que os outros não têm (idade, tipo de negócio, nacionalidade). Com 5 casos, qualquer padrão pode ser acaso:
serve para formular hipóteses (o *retrato do ideal* usa idade até 24, brasileiro e compra paga), não para prever.
"""),
])

# ---------------------------------------------------------------- Passo 03
salvar("Passo_03_ritmo_dos_contratados.ipynb", [
    md("""
# Passo 03 — O ritmo: cada jogador contra o próprio ritmo

Princípio herdado dos projetos RITMA: **comparar a pessoa com ela mesma**, não com a média. Aqui, o jogador "recente" (últimos 10 jogos disponíveis) contra o jogador "habitual" (a carreira dele no clube).
Lesões confirmadas pela imprensa saem da conta; problemas que limitam sem afastar (como a pubalgia do Kaio Jorge) ficam registrados à parte.
"""),
    py(INICIO + CONTRATACOES),
    py(r"""
d = contratacoes()
fig, ax = plt.subplots(figsize=(12, 6.5))
quem = calor_com_nomes(ax, d, "Tendência", "Veredito", ORDEM)
ax.set_title("Tendência recente x veredito (número de jogadores e quem são)"); ax.set_ylabel(""); ax.set_xlabel("")
plt.show()
quem                                           # a mesma tabela com os nomes completos, para copiar ou filtrar
"""),
    md("## Ritmo habitual e recente de cada um"),
    py(r"""
hab, rec = "Ritmo habitual: % dos minutos", "Ritmo recente: % dos minutos"
x = d.dropna(subset=[hab, rec]).sort_values(hab).reset_index(drop=True)
fig, ax = plt.subplots(figsize=(8, 0.3 * len(x) + 1.5))
for i, l in x.iterrows():
    ax.plot([l[hab], l[rec]], [i, i], c="lightgray", lw=2, zorder=1)
    ax.scatter(l[hab], i, c="#455a64", s=40, zorder=2)
    ax.scatter(l[rec], i, c=CORES[l.Veredito], s=70, zorder=3, edgecolor="white")
ax.set_yticks(range(len(x))); ax.set_yticklabels(x.Jogador, fontsize=8)
ax.xaxis.set_major_formatter(PercentFormatter(1)); ax.set_xlabel("% dos minutos possíveis (quando disponível)")
ax.scatter([], [], c="#455a64", s=40, label="Ritmo habitual")
for k in ORDEM:
    ax.scatter([], [], c=CORES[k], s=70, label=f"Ritmo recente: {k}")
ax.legend(loc="lower right", fontsize=8); ax.set_title("Ritmo habitual (cinza escuro) e recente (cor = veredito do Felipe)")
plt.show()
"""),
    md("## Quanto tempo levaram para estrear e para virar titular firme"),
    py(r"""
fig, axs = plt.subplots(2, 1, figsize=(14, 12), sharey=False)        # um embaixo do outro: espaço para os nomes
for ax, col in zip(axs, ["Meses até estrear", "Meses até titularidade firme"]):
    pontos_com_nomes(ax, d, "Veredito", col, ORDEM, CORES, tamanho=60, fonte=7.5)
    ax.set_title(col); ax.set_ylabel("Meses desde a chegada"); ax.set_xlabel("Veredito")
plt.tight_layout(); plt.show()
sem = d[d["Meses até titularidade firme"].isna()].Jogador.tolist()
print(f"{len(sem)} jogadores ainda não têm titularidade firme (ou não chegaram a ela):", ", ".join(sem))
"""),
    md("""
**Legenda:** *titularidade firme* = sequência de jogos como titular definida no cálculo do projeto (ver `scripts/calcular_ritmo.py`). Pontos ausentes = o jogador nunca chegou lá.
Falta ainda uma coluna de **observação qualitativa por data** (falha em gol, saúde, adaptação) ao lado do número; o `observacoes_conferidas.csv` já guarda as primeiras.
"""),
])

# ---------------------------------------------------------------- Passo 04
salvar("Passo_04_estilo_do_artur_jorge.ipynb", [
    md("""
# Passo 04 — Que jogador o Artur Jorge usa em cada posição?

Duas fontes: perfil físico e uso (ogol: idade, altura, pé, minutos) nos 4 clubes dele (Braga, Botafogo 2024, Al-Rayyan, Cruzeiro 2026) e
estilo de jogo (Simonetti Stats: prints "Resumo do jogador" enviados pelo Felipe, 15 indicadores por 90 min, em percentil entre os da posição).
**Não prova que o técnico "pede" esse perfil**: pode ser só o elenco que ele encontrou.
"""),
    py(INICIO),
    md("## Perfil físico e de uso dos zagueiros e laterais que ele usou de rotina"),
    py(r"""
j = pd.read_csv(D / "brutos" / "ogol_artur" / "jogadores_artur_jorge.csv")
x = j[j.papel.isin(["Rotina", "Rodízio"])]
print(sorted(x.posicao.unique()))
alvo = x[x.posicao.isin(["Zagueiro", "Lateral Direito", "Lateral Esquerdo", "Lateral direito", "Lateral esquerdo"])]
alvo.groupby(["posicao", "clube", "temporada"]).agg(jogadores=("jogador", "count"), idade_mediana=("idade", "median"),
                                                     altura_mediana_cm=("altura_cm", "median"), canhotos=("pe", lambda s: (s == "Canhoto").sum()),
                                                     quem=("jogador", lambda s: ", ".join(sorted(s)))).round(1)
"""),
    md("""
## Estilo dos laterais e dos zagueiros (percentil por indicador)

Verde = melhor entre os da posição no campeonato dele (Brasileirão ou Liga Portugal); vermelho = pior. Célula vazia = o jogador ficou em zero (o print traz um traço).
**ALVO** = jogador da lista de alvos futuros; **fora do período** = print que não é de uma temporada dele com o Artur.
"""),
    py(r"""
s = pd.read_csv(D / "manuais" / "simonetti_resumo_jogador.csv", sep=";")
s["Percentil"] = pd.to_numeric(s["Percentil"], errors="coerce")
ALVOS = {("Vitinho", 27), ("Lorenzo Silva Martins", 19)}
FORA = {("José Fonte", 41)}


def mapa(prefixo):
    x = s[s.Posição.str.startswith(prefixo)].copy()
    rot = []
    for _, l in x.iterrows():
        marca = " ALVO" if (l.Jogador, l.Idade) in ALVOS else (" fora do período" if (l.Jogador, l.Idade) in FORA else "")
        rot.append(f"{l.Jogador} ({l.Clube.replace('SAF ', '')}, {l.Idade}){marca}")
    x["Quem"] = rot
    p = x.pivot(index="Quem", columns="Indicador", values="Percentil")[list(dict.fromkeys(x.Indicador))]
    fig, ax = plt.subplots(figsize=(14, 0.55 * len(p) + 2.2))
    sns.heatmap(p, annot=True, fmt=".0f", cmap="RdYlGn", vmin=0, vmax=100, linewidths=.5, ax=ax, cbar_kws={"label": "Percentil entre os da posição"})
    ax.set_xlabel(""); ax.set_ylabel(""); plt.xticks(rotation=40, ha="right"); ax.set_title(f"Estilo dos {prefixo.lower()}s: percentil por indicador")
    plt.show()


mapa("Lateral")
mapa("Zagueiro")
"""),
    md("""
**Como ler:** linhas que se parecem entre si mostram um perfil que se repete; linhas muito diferentes mostram que o técnico usa o que o elenco oferece.
Nos zagueiros, o que mais se repete é finalização e passe progressivo altos; defesa e duelos varia muito de jogador para jogador. Os números exatos estão em `relatorios/estilo_zagueiros_artur.xlsx` e `estilo_laterais_artur.xlsx`.
"""),
    md("""
## Correlação entre os laterais: quem se parece com quem?

Cada lateral vira um **perfil de 15 números** (o percentil de cada indicador). A correlação entre dois perfis mede se os dois são fortes e fracos **nas mesmas coisas**:
+1 = perfis iguais no formato; 0 = nada em comum; −1 = opostos (um é forte onde o outro é fraco).
Usamos a correlação de **Spearman** (por ordem), que aguenta melhor poucos pontos e valores extremos. Traço no print (o jogador ficou em zero) entra como percentil 0.

**Cuidados:** são 15 indicadores por jogador, então cada correlação se apoia em 15 pontos (com 15 pontos, |r| abaixo de ~0,5 pode ser acaso).
O percentil é dentro do campeonato de cada um (Lorenzo na Série B, Víctor Gómez na Liga Portugal); a correlação compara o **formato** do perfil, não o nível.
"""),
    py(r"""
lat = s[s.Posição.str.startswith("Lateral")].copy()
lat["Percentil"] = lat["Percentil"].fillna(0)          # traço no print = ficou em zero no indicador
lado = {"Lateral direito": "LD", "Lateral esquerdo": "LE"}
lat["Quem"] = [f"{j} ({lado[p]}, {c.replace('SAF ', '')}, {i})" + (" ALVO" if (j, i) in ALVOS else "")
               for j, p, c, i in zip(lat.Jogador, lat.Posição, lat.Clube, lat.Idade)]
perf = lat.pivot(index="Quem", columns="Indicador", values="Percentil")
corr = perf.T.corr(method="spearman")
# 1) a ordem por semelhança: a mesma que a árvore do clustermap calcula (só pegamos a ordem e fechamos a figura)
g = sns.clustermap(corr)
ordem = corr.index[g.dendrogram_row.reordered_ind]
plt.close(g.fig)

# 2) só a metade de baixo, sem a diagonal (que é sempre 1,00): a matriz é espelhada, a outra metade repete os números
c = corr.loc[ordem, ordem].iloc[1:, :-1]
mask = np.triu(np.ones_like(c, dtype=bool), k=1)
fig, ax = plt.subplots(figsize=(10, 8))
sns.heatmap(c, mask=mask, annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1, linewidths=.5, ax=ax,
            cbar_kws={"label": "Correlação de Spearman"})
ax.grid(False)                                   # sem isso a grade aparece na metade escondida
ax.set_xlabel(""); ax.set_ylabel("")
ax.set_title("Laterais: correlação entre os perfis (ordenados por semelhança)")
plt.show()
"""),
    md("""
**Como ler:** cada quadrado cruza o jogador da linha com o da coluna (só a metade de baixo, porque a de cima repete os mesmos números).
A ordem das linhas segue a semelhança (agrupamento hierárquico): vizinhos na lista se parecem mais. Vermelho = perfis parecidos; azul = perfis opostos; branco = nada em comum.
Abaixo, para cada lateral, o mais parecido e o mais diferente, e o quanto cada alvo se parece com os laterais do Artur do mesmo lado.
"""),
    py(r"""
linhas = []
for q in corr.index:
    outros = corr.loc[q].drop(q)
    linhas.append({"Lateral": q, "Mais parecido": outros.idxmax(), "r": round(outros.max(), 2),
                   "Mais diferente": outros.idxmin(), "r ": round(outros.min(), 2)})
display(pd.DataFrame(linhas))

for (j, i) in sorted(ALVOS):
    alvo = [q for q in corr.index if q.startswith(f"{j} (") and f", {i})" in q]
    if not alvo:
        continue
    a = alvo[0]
    sig = "LD" if "(LD" in a else "LE"
    ref = [q for q in corr.index if f"({sig}," in q and "ALVO" not in q]
    print(f"{a}: correlação com os laterais do Artur do mesmo lado ->",
          ", ".join(f"{q.split(' (')[0]} {corr.loc[a, q]:+.2f}" for q in sorted(ref, key=lambda q: -corr.loc[a, q])))
"""),
    md("""
## Quais indicadores andam juntos nos laterais?

Correlação entre indicadores, usando os 8 laterais. **Com 8 jogadores isto é só uma pista** (|r| precisa passar de ~0,7 para não ser acaso);
serve para ver, por exemplo, se quem cria muito também defende pouco, e para escolher indicadores não repetidos no filtro de "gêmeos" do Simonetti.
"""),
    py(r"""
ci = perf.corr(method="spearman")
fig, ax = plt.subplots(figsize=(11, 9))
mask = np.triu(np.ones_like(ci, dtype=bool))
# no desenho, tira a 1ª linha e a última coluna (ficariam vazias); a conta dos pares abaixo usa a matriz inteira
sns.heatmap(ci.iloc[1:, :-1], mask=mask[1:, :-1], annot=True, fmt=".1f", cmap="RdBu_r", vmin=-1, vmax=1, linewidths=.5, ax=ax,
            cbar_kws={"label": "Correlação de Spearman (8 laterais)"}, annot_kws={"size": 7})
ax.grid(False)
ax.set_title("Indicadores dos laterais: quais andam juntos")
plt.show()
pares = ci.where(~mask).stack().dropna().sort_values()          # dropna: tira a diagonal e indicadores sem variação
print("Pares mais opostos:", "; ".join(f"{a} x {b} {v:+.2f}" for (a, b), v in pares.head(3).items()))
print("Pares mais juntos:", "; ".join(f"{a} x {b} {v:+.2f}" for (a, b), v in pares.tail(3).items()))
"""),
    md("""
### Quem está por trás de cada par

Os quatro pares de indicadores com correlação mais forte (positiva ou negativa), com o nome de cada lateral.
Em cada gráfico dá para ver se o par anda junto por causa de todos ou de um ou dois jogadores que puxam a correlação.
"""),
    py(r"""
curto = {q: q.split(" (")[0] + (f" {q.split(', ')[-1].split(')')[0]}" if q.startswith("Vitinho") else "") + (" ALVO" if "ALVO" in q else "")
         for q in perf.index}                                  # nome curto; os dois Vitinhos levam a idade
top = pares.reindex(pares.abs().sort_values(ascending=False).index).head(4)
fig, axs = plt.subplots(2, 2, figsize=(13, 10))
for ax, ((ia, ib), r) in zip(axs.flat, top.items()):
    ax.scatter(perf[ia], perf[ib], s=70, c=["#ef6c00" if "ALVO" in q else "#1565c0" for q in perf.index], edgecolor="white", zorder=3)
    # cada nome procura um canto livre (acima/abaixo, direita/esquerda); caixas medidas em unidades do gráfico
    lugares = [(2, 1.5, "left"), (-2, 1.5, "right"), (2, -5, "left"), (-2, -5, "right"), (2, 6.5, "left"), (2, -10, "left")]
    caixas = []
    pontos = {q: (perf.loc[q, ia] - 2.5, perf.loc[q, ia] + 2.5, perf.loc[q, ib] - 2.5, perf.loc[q, ib] + 2.5) for q in perf.index}
    for q in perf.sort_values([ib, ia], ascending=False).index:
        px, py_ = perf.loc[q, ia], perf.loc[q, ib]
        larg = 1.25 * len(curto[q])
        ocupado = caixas + [c for k, c in pontos.items() if k != q]      # nomes já postos e os pontos dos outros
        for dx, dy, ha in lugares:
            x0 = px + dx if ha == "left" else px + dx - larg
            cx = (x0, x0 + larg, py_ + dy, py_ + dy + 3.4)
            if not any(cx[0] < c[1] and c[0] < cx[1] and cx[2] < c[3] and c[2] < cx[3] for c in ocupado):
                break
        caixas.append(cx)
        ax.text(px + dx, py_ + dy, curto[q], fontsize=8, ha=ha, va="bottom")
    ax.set_xlabel(f"{ia} (percentil)"); ax.set_ylabel(f"{ib} (percentil)")
    ax.set_xlim(-8, 118); ax.set_ylim(-8, 108)
    ax.set_title(f"{ia} x {ib}: Spearman {r:+.2f}", fontsize=10)
axs.flat[0].scatter([], [], c="#1565c0", label="lateral do Artur"); axs.flat[0].scatter([], [], c="#ef6c00", label="alvo")
axs.flat[0].legend(fontsize=8, loc="lower right")
plt.tight_layout(); plt.show()
"""),
])

# ---------------------------------------------------------------- Passo 05
salvar("Passo_05_dá_para_fazer_machine_learning.ipynb".replace("á", "a"), [
    md("""
# Passo 05 — Contratações: já dá para treinar um modelo? Um teste honesto

**Pergunta:** só com o que se sabia **antes** de o jogador chegar (idade, nacionalidade, tipo de negócio, valor, de onde veio,
os 2 anos anteriores), dá para prever quem vira **Sucesso** no veredito do Felipe?

| Etapa | Seção |
|---|---|
| 1. Coleta | as 34 contratações |
| 2. Tratamento | o rótulo e a janela "antes" |
| 3. Nulos | valor pago vazio: quando é zero e quando é segredo |
| 4. Outliers | quem foge do grupo |
| 5. Exploração | Sucesso x outros, variável a variável |
| 6. Variáveis | o que pode entrar e o que é vazamento |
| 7. Modelo x modelo burro | e a armadilha do leave-one-out |
| 8. Teste de permutação | o resultado é melhor que embaralhar os rótulos? |
| 9. Resultado | o "retrato" do Sucesso e por que ainda não é regra |
| 10. Limites | o que falta para virar modelo |
"""),
    py(INICIO + CONTRATACOES + r"""
import warnings
from scipy.stats import mannwhitneyu
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import LeaveOneOut, RepeatedStratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings("ignore", category=UserWarning)

EXTERIOR = {"Juventus", "Independiente del Valle", "Udinese", "Sassuolo", "Cerro Porteño", "Arsenal", "Bournemouth", "Besiktas", "Millonarios",
            "Zenit", "LA Galaxy", "Racing Club", "Neom SC", "Al-Nassr", "Al-Ettifaq"}
d = contratacoes()
d["Veio do exterior"] = d["Veio de"].isin(EXTERIOR)
d["Atacante"] = d.Grupo.eq("Atacante")
"""),
    md("""
## 1. Coleta

Todas as contratações da gestão Pedrinho (desde 29/04/2024): lista montada da imprensa e conferida no ogol, com minutos jogo a jogo no Cruzeiro
e os jogos das duas temporadas anteriores à chegada. O rótulo é o **veredito do Felipe** (Sucesso, Meio-termo, Fracasso; "Ainda cedo" fica de fora).
"""),
    py(r"""
print(f"{len(d)} contratações | veredito: " + ", ".join(f"{k} {v}" for k, v in d.Veredito.value_counts().items()))
pd.crosstab(d.Tipo, d.Veredito).reindex(columns=ORDEM, fill_value=0)
"""),
    md("""
## 2. Tratamento

- **Rótulo:** Sucesso = 1, Meio-termo e Fracasso = 0. Os 9 "Ainda cedo" saem do treino (o desfecho deles ainda não existe).
- **"Antes":** jogos, minutos, nota e gols por 90 das **duas temporadas anteriores à chegada** no ogol. Nada do que aconteceu no Cruzeiro entra.

## 3. Nulos
"""),
    py(r"""
x = d[d.Veredito != "Ainda cedo"].reset_index(drop=True)
y = x.Veredito.eq("Sucesso").astype(int).to_numpy()
num = ["Idade na chegada", "Valor pago (M €)", "Antes: jogos (2 anos)", "Antes: minutos", "Antes: nota média", "Antes: gols por 90"]
display(pd.DataFrame({"% vazio": (100 * x[num].isna().mean()).round(0)}))
pd.crosstab(x.Tipo, x["Valor pago (M €)"].isna().map({True: "valor vazio", False: "valor preenchido"}))
"""),
    md("""
Só o **valor pago** tem vazios, e eles têm dois sentidos diferentes:
- **Livre e empréstimo:** não houve compra. Vazio = **0**, e é o valor correto.
- **Compra sem valor:** o valor não foi divulgado. Aí 0 seria mentira; o certo é tratar como "desconhecido".
"""),
    py(r"""
x["Valor pago"] = np.where(x.Tipo.eq("Compra"), x["Valor pago (M €)"], 0.0)       # compra sem valor fica vazia (desconhecido)
print("Compras sem valor divulgado:", ", ".join(x[x.Tipo.eq("Compra") & x["Valor pago"].isna()].Jogador) or "nenhuma")
"""),
    md("""
## 4. Outliers
"""),
    py(r"""
mostrar = ["Idade na chegada", "Valor pago", "Antes: minutos", "Antes: nota média"]
fig, eixos = plt.subplots(2, 2, figsize=(14, 12), layout="constrained")
g = x.assign(Grupo=np.where(np.asarray(y) == 1, "Sucesso", "Outros"))
cores_g = {"Outros": "#90a4ae", "Sucesso": CORES["Sucesso"]}
for ax, col in zip(eixos.flat, mostrar):
    pontos_com_nomes(ax, g, "Grupo", col, ["Outros", "Sucesso"], cores_g, tamanho=50, fonte=7)
    for k, rot in enumerate(["Outros", "Sucesso"]):
        ax.hlines(g.loc[g.Grupo == rot, col].median(), k - 0.12, k + 0.12, color="#202124", linewidth=2, zorder=2)   # só sobre os pontos, atrás dos nomes
    ax.set_title(col); ax.set_xlabel("")
fig.suptitle("Cada ponto é um jogador (com o nome); o traço preto é a mediana do grupo")
salvar_figura(fig, "contratacoes_antes_por_veredito")
plt.show()
x.loc[x["Valor pago"].fillna(0).nlargest(1).index.union(x["Antes: minutos"].nsmallest(2).index),
      ["Jogador", "Veredito", "Valor pago", "Antes: minutos", "Antes: jogos (2 anos)"]]
"""),
    md("""
Nenhum valor impossível. Fogem do grupo:
- **Gerson** (27 M €) puxa a escala do valor pago sozinho;
- **Bruno Rodrigues** e **Kaio Jorge** chegaram com poucos minutos nos 2 anos anteriores (menos de 1.000).

Esses jogadores **ficam**, porque são casos reais. Mas com 25 jogadores, um caso desses muda a média inteira: por isso a comparação usa **mediana** e postos (seção 5).

## 5. Exploração

Sucesso contra os outros, variável a variável. O teste de Mann-Whitney compara as **ordens** dos valores, não as médias,
e por isso não se deixa levar por um Gerson. **p** = chance de uma diferença desse tamanho aparecer por acaso.
"""),
    py(r"""
linhas = []
for col in ["Idade na chegada", "Valor pago", "Antes: jogos (2 anos)", "Antes: minutos", "Antes: nota média", "Antes: gols por 90"]:
    a, b = x[col][y == 1].dropna(), x[col][y == 0].dropna()
    linhas.append({"variável": col, "mediana Sucesso": round(a.median(), 2), "mediana outros": round(b.median(), 2),
                   "p (Mann-Whitney)": round(mannwhitneyu(a, b).pvalue, 3)})
pd.DataFrame(linhas)
"""),
    md("""
Só **idade** e **valor pago** se aproximam de uma diferença real: os Sucessos chegaram com uns 22 anos e custaram mais. Dois cuidados:
- foram 6 testes; com 6 tentativas, a chance de **um** p abaixo de 0,05 sair por puro acaso é de cerca de 26%;
- valor pago e tipo de negócio são a mesma informação: todo Sucesso foi compra, e livre ou empréstimo vale 0 por definição.

**Jogos, minutos, nota e gols antes da chegada não separam nada.** Com 5 sucessos, até uma diferença verdadeira tem dificuldade de aparecer:
é falta de amostra, não prova de que não existe.

## 6. Variáveis

| Pode entrar (antes da chegada) | Vazamento (não pode) |
|---|---|
| idade, brasileiro, compra paga, valor pago, veio do exterior, atacante | minutos, nota e gols **no Cruzeiro** |
| jogos, minutos, nota e gols por 90 nos 2 anos anteriores | ritmo, papel, técnicos que o usaram, tendência |

Regra prática: cerca de **10 casos do evento raro por variável**. Com 5 sucessos, os dados sustentam **meia variável**; usamos 10.

## 7. Modelo x modelo burro (e a armadilha do leave-one-out)

Regressão logística com as 10 variáveis, avaliada de dois jeitos:
- **leave-one-out:** cada jogador é previsto por um modelo treinado com os outros 24;
- **5 partes repetidas 200 vezes:** cada parte tem exatamente 1 sucesso.
"""),
    py(r"""
cols = ["Idade na chegada", "Brasileiro", "Compra paga", "Valor pago", "Veio do exterior", "Atacante",
        "Antes: jogos (2 anos)", "Antes: minutos", "Antes: nota média", "Antes: gols por 90"]
X = x[cols].astype(float)
modelo = lambda: make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=0.3, max_iter=1000))
auc_loo = roc_auc_score(y, cross_val_predict(modelo(), X, y, cv=LeaveOneOut(), method="predict_proba")[:, 1])

rep = RepeatedStratifiedKFold(n_splits=5, n_repeats=200, random_state=0)
aucs, partes = [], list(rep.split(X, y))
for r in range(200):
    p = np.empty(len(y))
    for tr, te in partes[5 * r: 5 * r + 5]:
        p[te] = modelo().fit(X.iloc[tr], y[tr]).predict_proba(X.iloc[te])[:, 1]
    aucs.append(roc_auc_score(y, p))
aucs = np.array(aucs)
print(f"AUC leave-one-out: {auc_loo:.2f}")
print(f"AUC 5 partes x 200: mediana {np.median(aucs):.2f} (90% entre {np.percentile(aucs, 5):.2f} e {np.percentile(aucs, 95):.2f}) | modelo burro = 0,50")
"""),
    md("""
O leave-one-out dá um AUC bem **abaixo** de 0,5, como se o modelo acertasse ao contrário. **Isso é um artefato do método, não do modelo.**
Quando o jogador que sai é um Sucesso, sobram 4 sucessos em 24 no treino; quando sai um dos outros, sobram 5 em 24.
O modelo "aprende" essa diferença de proporção e dá ao Sucesso que ficou de fora uma chance um pouco **menor**, sempre.
Com sinal fraco, só esse viés aparece. A validação em 5 partes sofre bem menos com isso; nela o AUC fica entre 0,33 e 0,53 (mediana 0,44),
abaixo ou em cima do modelo burro: **o modelo não acha sinal**.

## 8. Teste de permutação

A prova definitiva: embaralhar os rótulos (dar o "Sucesso" a 5 jogadores sorteados), refazer tudo e ver quantas vezes o embaralhado
vai tão bem quanto o real. Se o real não se destaca, não há o que aprender.
"""),
    py(r"""
rng = np.random.default_rng(1)
emb = []
for _ in range(300):
    yp = rng.permutation(y)
    emb.append(roc_auc_score(yp, cross_val_predict(modelo(), X, yp, cv=LeaveOneOut(), method="predict_proba")[:, 1]))
emb = np.array(emb)
fig, ax = plt.subplots(figsize=(7, 3.4))
ax.hist(emb, bins=20, color="#90a4ae", edgecolor="white")
ax.axvline(auc_loo, color=CORES["Sucesso"], linewidth=2.5)
ax.text(auc_loo, ax.get_ylim()[1] * 0.92, "  rótulos reais", color=CORES["Sucesso"])
ax.set_xlabel("AUC leave-one-out com rótulos embaralhados (300 sorteios)"); ax.set_ylabel("sorteios")
salvar_figura(fig, "contratacoes_permutacao")
plt.show()
print(f"média embaralhada {emb.mean():.2f} (não 0,50: é o mesmo viés da seção 7) | "
      f"{100 * (emb >= auc_loo).mean():.0f}% dos sorteios foram tão bem ou melhor que o real")
"""),
    md("""
Os rótulos verdadeiros ficam **no meio** dos embaralhados. O veredito do Felipe, hoje, não é previsível pelas variáveis de antes da chegada,
pelo menos não com 25 casos. O histograma também confirma a seção 7: mesmo com rótulos sorteados, o leave-one-out fica abaixo de 0,5.

## 9. Resultado: o "retrato" do Sucesso

Os 5 sucessos têm traços em comum: **compra paga, até 24 anos na chegada, brasileiro**. É o retrato usado para avaliar alvos (`avaliar_alvos.py`).
"""),
    py(r"""
retrato = x.Tipo.eq("Compra") & (x["Idade na chegada"] <= 24) & x.Brasileiro
t = pd.crosstab(retrato.map({True: "cumpre o retrato", False: "não cumpre"}).rename("retrato"), x.Veredito).reindex(columns=ORDEM[:3], fill_value=0)
t["% Sucesso"] = (100 * t.Sucesso / t.sum(axis=1)).round(0)
t
"""),
    md("""
Quem cumpre o retrato acertou mais (3 de 7, contra 2 de 18). **Mas atenção: o retrato foi tirado desses mesmos 5 sucessos.**
Testar uma regra nos dados de onde ela saiu é como corrigir a prova com o gabarito que você mesmo escreveu: sempre parece bom.
O teste de verdade são as contratações **"Ainda cedo"** e as próximas janelas. Quando o veredito delas sair, a regra passa ou cai.

## 10. Limites: o que falta para virar modelo

| Falta | Como |
|---|---|
| **Mais casos** | Contratações de 2018 a abril de 2024, com veredito do Felipe. Meta: 100 ou mais, com 20 ou mais sucessos. |
| **Estatísticas por 90 antes da chegada** | A API-Football (já coletada) tem passes, duelos, dribles e desarmes por temporada para quem veio da Série A/B ou de liga coberta. |
| **Técnico na chegada** | A tabela de técnicos por jogo existe; falta ligar ao veredito (um mesmo jogador rende diferente com outro técnico). |
| **Critério de sucesso escrito** | O veredito mistura rendimento e expectativa (preço). Registrar o critério ao lado do veredito deixa o rótulo estável. |

Até lá, este notebook é a **linha de base**: quando houver mais casos, o mesmo teste roda de novo e mostra se o sinal apareceu.
"""),
])

# ---------------------------------------------------------------- Passo 06
salvar("Passo_06_setores_do_artur_jorge.ipynb", [
    md("""
# Passo 06 — O que faz o Artur Jorge usar um jogador, setor por setor?

Dados do ogol de todos os jogadores dos elencos dele: Braga 2022/23 e 2023/24, Botafogo 2024, Al-Rayyan 2024/25 e 2025/26, Cruzeiro 2026 (202 jogador-temporada).
**Uso** = % dos minutos possíveis desde que o jogador chegou ao clube (0 a 100). Para cada setor (goleiro, defesa, meio, ataque), medimos a **correlação de Spearman**
entre o uso e cada característica: idade, altura, nota média do ogol, gols por 90 min, ser brasileiro e ser canhoto.

**Como ler a correlação:** +1 = quanto maior a característica, mais ele joga; −1 = quanto maior, menos joga; perto de 0 = não faz diferença.
Uma estrela (*) = p < 0,05 (dificilmente é acaso). **Não é causa:** nota e gols também sobem porque quem joga mais tem mais chance de ir bem; idade e altura não têm esse problema.
O ogol não tem passes, duelos nem xG: o estilo de jogo (Simonetti) só existe para laterais e zagueiros (Passo 04).
"""),
    py(INICIO + r"""
from scipy.stats import spearmanr

SETOR = {"Goleiro": "Goleiro", "Zagueiro": "Defesa", "Lateral direito": "Defesa", "Lateral esquerdo": "Defesa", "Defensor (sem lado)": "Defesa",
         "Volante": "Meio", "Meia central": "Meio", "Meia": "Meio", "Meia ofensivo": "Meio",
         "Ponta": "Ataque", "Centroavante": "Ataque", "Segundo atacante": "Ataque"}
ORDEM_SET = ["Goleiro", "Defesa", "Meio", "Ataque"]
j = pd.read_csv(D / "brutos" / "ogol_artur" / "jogadores_artur_jorge.csv")
j["Setor"] = j.posicao.map(SETOR)
j = j.dropna(subset=["Setor"]).copy()
j["Uso"] = j.pct_minutos_desde_chegada.clip(upper=100)
j["Clube-temporada"] = j.clube + " " + j.temporada.astype(str)
j["Nota (5+ jogos)"] = j.nota_media.where(j.jogos >= 5)
j["Gols por 90 (450+ min)"] = (j.gols / j.minutos * 90).where(j.minutos >= 450)
j["Brasileiro"] = j.brasileiro.astype(str).str.lower().isin(["true", "sim", "1"]).astype(int)
j["Canhoto"] = j.pe.eq("Canhoto").astype(int)
VARS = {"Idade": "idade", "Altura (cm)": "altura_cm", "Nota (5+ jogos)": "Nota (5+ jogos)", "Gols por 90 (450+ min)": "Gols por 90 (450+ min)",
        "Brasileiro": "Brasileiro", "Canhoto": "Canhoto"}
print(j.groupby("Setor").size().reindex(ORDEM_SET).rename("jogador-temporada").to_string())
"""),
    md("## Correlação entre uso e cada característica, por setor"),
    py(r"""
linhas = []
for s in ORDEM_SET:
    g = j[j.Setor == s]
    for nome, col in VARS.items():
        x = g[[col, "Uso"]].dropna()
        if len(x) >= 6 and x[col].nunique() > 1:
            r, p = spearmanr(x[col], x["Uso"])
            linhas.append({"Setor": s, "Característica": nome, "rho": round(r, 2), "p": round(p, 3), "n": len(x)})
res = pd.DataFrame(linhas)
rho = res.pivot(index="Setor", columns="Característica", values="rho").reindex(index=ORDEM_SET, columns=list(VARS))
lab = res.assign(t=lambda d: d.rho.map("{:+.2f}".format) + np.where(d.p < .05, "*", "") + "\nn=" + d.n.astype(str)) \
         .pivot(index="Setor", columns="Característica", values="t").reindex(index=ORDEM_SET, columns=list(VARS))
fig, ax = plt.subplots(figsize=(11, 4.2))
sns.heatmap(rho, annot=lab, fmt="", cmap="RdBu_r", vmin=-1, vmax=1, linewidths=.5, ax=ax, cbar_kws={"label": "Spearman: característica x uso"})
ax.set_xlabel(""); ax.set_ylabel(""); ax.set_title("O que acompanha o uso pelo Artur Jorge, setor por setor (* = p < 0,05)")
plt.xticks(rotation=20, ha="right"); plt.show()
res.sort_values(["Setor", "p"])
"""),
    md("""
**Legenda:** vermelho = quem tem mais da característica joga mais; azul = joga menos; *n* = quantos jogador-temporada entram na conta.
"""),
    md("## O padrão se repete em cada clube? Idade e uso, setor por setor"),
    py(r"""
g = sns.FacetGrid(j, col="Setor", col_order=ORDEM_SET, hue="Clube-temporada", height=3.6, aspect=.95, palette="tab10")
g.map_dataframe(sns.scatterplot, x="idade", y="Uso", s=45, alpha=.8)
g.add_legend(title="Clube-temporada")
g.set_axis_labels("Idade (anos)", "Uso (% dos minutos desde a chegada)")
g.fig.suptitle("Idade x uso: cada ponto é um jogador numa temporada", y=1.04)
plt.show()
"""),
    py(r"""
por_clube = []
for (s, c), g in j.groupby(["Setor", "Clube-temporada"]):
    x = g[["idade", "Uso"]].dropna()
    if len(x) >= 5:
        por_clube.append({"Setor": s, "Clube-temporada": c, "rho idade x uso": round(spearmanr(x.idade, x.Uso)[0], 2), "n": len(x)})
t = pd.DataFrame(por_clube).pivot(index="Clube-temporada", columns="Setor", values="rho idade x uso").reindex(columns=ORDEM_SET)
fig, ax = plt.subplots(figsize=(7, 3.6))
sns.heatmap(t, annot=True, fmt="+.2f", cmap="RdBu_r", vmin=-1, vmax=1, linewidths=.5, ax=ax, cbar_kws={"label": "Spearman idade x uso"})
ax.set_title("Idade x uso em cada clube (só com 5+ jogadores no setor)"); ax.set_ylabel(""); plt.show()
"""),
    md("""
**Como ler:** se a cor da mesma coluna (setor) muda de sinal de um clube para outro, a idade não é critério fixo dele naquele setor: ele usa o que o elenco oferece.
Com 5 a 15 jogadores por célula, cada número sozinho é fraco; o que vale é a repetição entre os clubes.
"""),
    md("## Perfil de quem ele usa de rotina, por setor (medianas)"),
    py(r"""
perf = j.groupby(["Setor", "papel"]).agg(jogadores=("jogador", "count"), idade=("idade", "median"), altura_cm=("altura_cm", "median"),
                                          nota=("Nota (5+ jogos)", "median"), brasileiros=("Brasileiro", "mean"), canhotos=("Canhoto", "mean")).round(2)
perf.reindex(pd.MultiIndex.from_product([ORDEM_SET, ["Rotina", "Rodízio", "Reserva"]]), fill_value=np.nan).dropna(how="all")
"""),
    md("""
**Papel:** Rotina = 40% dos minutos ou mais; Rodízio = 15% a 40%; Reserva = menos de 15% (mesmo critério do `perfil_artur_jorge.xlsx`).
*brasileiros* e *canhotos* são frações (0,30 = 30%).

**Próximo passo possível:** o estilo por setor (passes, duelos, finalizações) para meio e ataque depende de prints "Resumo do jogador" do Simonetti dos volantes, meias e atacantes de rotina do Artur, como foi feito com laterais e zagueiros.
"""),
])

# ---------------------------------------------------------------- Passo 07
salvar("Passo_07_selecoes_dos_contratados.ipynb", [
    md("""
# Passo 07 — Os contratados já tinham passado por seleção?

Para cada contratado da gestão Pedrinho, o ogol lista os jogos por **seleções** (página "equipes"): principal e de base (S15, S17, S20, S23).
Pergunta: ter passado por seleção (base ou principal) acompanha o veredito do Felipe?
"Foi à seleção" = pelo menos 1 jogo registrado no ogol (convocação sem entrar em campo não conta).

A pergunta irmã, **"seleção de base é sinal de sucesso na base?"**, foi para o projeto `Base_Copinha` (Passo 03).
"""),
    py(INICIO),
    md("## Contratados da gestão Pedrinho: seleção x veredito"),
    py(r"""
f = D / "brutos" / "selecoes" / "equipes_jogadores.csv"
e = pd.read_csv(f, dtype=str)
e = e[e.grupo.eq("contratado") & e.secao.str.startswith("Seleção", na=False)].copy()
e["j"] = pd.to_numeric(e.jogos, errors="coerce").fillna(0)
sel = pd.DataFrame({"Jogos seleção principal": e[e.secao.str.contains("Profissionais")].groupby("link").j.sum(),
                    "Jogos seleção de base": e[e.secao.str.contains("Outras")].groupby("link").j.sum()}).fillna(0)
perf = pd.read_csv(D / "brutos" / "ogol_jogadores_perfil.csv")[["link", "titulo"]]
perf["link"] = perf.link.str.rstrip("/"); perf["Jogador ogol"] = perf.titulo.str.split(" - ").str[0]
v = ler("ritmo_jogadores.csv")[["Jogador", "Seu veredito"]]
sel = perf.merge(sel, left_on="link", right_index=True, how="left").fillna({"Jogos seleção principal": 0, "Jogos seleção de base": 0})
print("contratados com página no ogol:", len(sel), "| com jogo pela seleção principal:", (sel["Jogos seleção principal"] > 0).sum(),
      "| com jogo por seleção de base:", (sel["Jogos seleção de base"] > 0).sum())
sel.sort_values("Jogos seleção principal", ascending=False)[["Jogador ogol", "Jogos seleção principal", "Jogos seleção de base"]].head(20)
"""),
    md("""
O cruzamento com o veredito precisa ligar o nome do ogol ao nome da planilha de contratações; os nomes diferentes (apelidos) ficam para conferir à mão.
"""),
    py(r"""
def chave(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn").strip()
sel["k"] = sel["Jogador ogol"].map(chave); v["k"] = v.Jogador.map(chave)
x = v.merge(sel, on="k", how="left")
x["Seleção principal?"] = np.where(x["Jogos seleção principal"] > 0, "Sim", np.where(x["Jogos seleção principal"].isna(), "sem ligação", "Não"))
display(pd.crosstab(x["Seu veredito"], x["Seleção principal?"]).reindex(ORDEM))
print("Sem ligação pelo nome:", ", ".join(x[x["Seleção principal?"] == "sem ligação"].Jogador))
"""),
])



# ---------------------------------------------------------------- Passo 08
salvar("Passo_08_scouting_por_perfil_api.ipynb", [
    md("""
# Passo 08 — Scouting por perfil com a API-Football: tratar, medir e achar "gêmeos"

**Pergunta:** com as estatísticas jogo a jogo da API (Série A, B, sul-americanos, Europa), dá para descrever o **estilo** de cada jogador
na função dele e achar jogadores parecidos com os que o Artur Jorge usa?

| Etapa | Seção |
|---|---|
| 1. Coleta | ligas, temporadas e o que veio |
| 2. Tratamento | o que saiu e por quê (`scripts/api_perfis.py`) |
| 3. Nulos | vazio = zero, e onde não é |
| 4. Outliers | por 90 com poucos minutos |
| 5. Exploração | função pelo grid x posição da API; o retrato de cada função |
| 6. Variáveis | as 17 métricas do perfil |
| 7. Perfil x sorteio | o perfil reconhece o mesmo jogador no ano seguinte? |
| 8. Estabilidade | quais métricas são estilo e quais são ruído |
| 9. Resultado | gêmeos de jogadores do Botafogo 2024 do Artur |
| 10. Limites | |
"""),
    py(INICIO + r"""
from scipy.stats import spearmanr
AZUL, CINZA = "#1a73e8", "#9aa0a6"
API = D / "api_football"
pf = pd.read_parquet(D / "tratados" / "api_perfis_temporada.parquet")    # gerado por scripts\api_perfis.py
MIN_MINUTOS = 900
print(f"{len(pf):,} jogador-temporada | {(pf.minutos >= MIN_MINUTOS).sum():,} com {MIN_MINUTOS}+ minutos".replace(",", "."))
"""),
    md("""
## 1. Coleta

API-Football (plano Pro, um mês): partidas, escalações com posição no campo (grid), estatísticas de cada jogador em cada jogo e posse de bola.
As ligas de base (sub-20, Copinha, sub-17) vieram **sem** estatística individual: entram só com placar e escalação.
"""),
    py(r"""
p = pd.read_parquet(API / "partidas.parquet")
j = pd.read_parquet(API / "jogadores_partida.parquet", columns=["fixture_id"]).drop_duplicates()
p["tem_estatistica_individual"] = p.fixture_id.isin(j.fixture_id)
cob = (p.groupby(["pais", "liga"], observed=True)
         .agg(temporadas=("temporada", lambda t: f"{t.min()}–{t.max()}" if t.nunique() > 1 else str(t.min())),
              partidas=("fixture_id", "size"), pct_com_estatistica=("tem_estatistica_individual", "mean"))
         .reset_index())
cob["pct_com_estatistica"] = (100 * cob.pct_com_estatistica).round(0)
print(f"{len(p):,} partidas em {len(cob)} competições".replace(",", "."))
cob.sort_values(["pct_com_estatistica", "partidas"], ascending=False).head(40)
"""),
    md("""
Temporadas europeias seguem o ano de início (2025 = 2025/26) e as em andamento aparecem com cobertura parcial.

## 2. Tratamento

O script `scripts/api_perfis.py` registra cada passo:
"""),
    py(r"""
pd.read_csv(R.parent / "referencias" / "api_perfis_tratamento.csv")
"""),
    md("""
- **Sem minutos:** a API lista todo relacionado; quem não entrou não tem estatística. Sai.
- **player_id 0:** jogador sem cadastro na API, não dá para juntar com outras partidas. Sai.
- **Duplicados:** a mesma pessoa duas vezes na mesma partida. Fica a linha com mais minutos.
- **Função tática:** o grid da escalação diz linha e coluna de cada titular (1:1 = goleiro). A própria escalação desenha a formação
  (por exemplo 4-2-3-1), e daí sai a função: lateral/ala nas pontas da defesa com 4 ou 5, volante na primeira linha do meio,
  ponta nas pontas da linha de ataque etc. A função da temporada é a que somou mais minutos.
- **Por 90 e PAdj:** tudo por 90 minutos. Desarmes e interceptações são multiplicados por 50/(100 − posse do time),
  porque quem tem a bola o jogo inteiro tem menos para desarmar.

## 3. Nulos
"""),
    py(r"""
jp = pd.read_parquet(API / "jogadores_partida.parquet")
jp = jp[jp.games_minutes > 0]
cols = ["goals_total", "goals_assists", "passes_total", "passes_key", "tackles_total", "tackles_interceptions",
        "duels_total", "dribbles_attempts", "games_rating"]
nul = pd.DataFrame({"% vazio": (100 * jp[cols].isna().mean()).round(1)})
nul["% zero (entre os preenchidos)"] = [round(100 * (pd.to_numeric(jp[c], errors="coerce") == 0).mean(), 1) for c in cols]
display(nul)
b = pf[pf.minutos >= MIN_MINUTOS]
print(f"Nos perfis com {MIN_MINUTOS}+ min: sem posse do time {100 * b.posse_media.isna().mean():.1f}% | "
      f"sem data de nascimento {100 * b.nascimento.isna().mean():.1f}% | sem nota {100 * b.nota.isna().mean():.1f}% | "
      f"sem função {100 * b.funcao.isna().mean():.1f}%")
"""),
    md("""
- Nas **contagens** (gols, desarmes, dribles), vazio quer dizer **zero**: a API não grava o que não aconteceu. Ela não é coerente nisso:
  em gols e passes decisivos o zero vem quase sempre vazio; em assistências vem escrito (47% de zeros entre os preenchidos). O sentido é o mesmo, e o tratamento troca vazio por 0.
- **Passes** vazios são diferentes: aparecem em ligas ou jogos em que a API não mediu passes. Ali zero seria mentira.
  O caso mais grave é a Série A: não há passes certos antes de setembro de 2020 nem duelos de agosto a dezembro de 2019. Regra: se numa partida **ninguém** tem valor
  numa métrica, a partida fica sem dado nela; com menos da metade dos minutos medidos, a métrica da temporada fica vazia.
- **Nota** vazia = jogo sem nota. Fica vazia e a média da temporada usa só os jogos com nota. A nota 0 (276 casos) também virou vazio.
- **Data de nascimento** vazia em poucos jogadores: a idade fica vazia e esses jogadores saem só do filtro de idade.

## 4. Outliers
"""),
    py(r"""
fig, ax = plt.subplots(figsize=(8, 3.8))
ax.scatter(pf.minutos, pf.gols_p90, s=4, alpha=0.25, color=CINZA)
ax.axvline(MIN_MINUTOS, color=AZUL, linewidth=1.5)
ax.text(MIN_MINUTOS + 60, pf.gols_p90.max() * 0.9, f"{MIN_MINUTOS} minutos", color=AZUL)
ax.set_xlabel("minutos na temporada"); ax.set_ylabel("gols por 90")
salvar_figura(fig, "api_outliers_minutos")
plt.show()
print("maior gols por 90 com menos de 90 min:", round(pf[pf.minutos < 90].gols_p90.max(), 1),
      "| com 900+ min:", round(pf[pf.minutos >= MIN_MINUTOS].gols_p90.max(), 2))
"""),
    md("""
Os valores absurdos (10, 20 gols por 90) são de quem jogou poucos minutos: um gol em 5 minutos vira 18 por 90. Não é erro de dado, é amostra pequena.
**Corte: 900 minutos** (10 jogos inteiros). Acima dele a nuvem se fecha e os maiores valores são de artilheiros de verdade.
Nenhuma contagem impossível na base (minutos até 123, passes até 175, interceptações até 12 por jogo).

## 5. Exploração

A função tática vem do grid; a API dá uma posição grossa (G, D, M, F). As duas concordam?
"""),
    py(r"""
b = pf[(pf.minutos >= MIN_MINUTOS) & pf.funcao.notna()].copy()
t = pd.crosstab(b.funcao, b.posicao_api.map({"G": "Goleiro (G)", "D": "Defensor (D)", "M": "Meio (M)", "F": "Atacante (F)"}))
t = t[["Goleiro (G)", "Defensor (D)", "Meio (M)", "Atacante (F)"]]
t
"""),
    md("""
Batem onde devem: zagueiro é D, centroavante é F, volante é M. As divergências também fazem sentido:
alas de linha de 5 aparecem como M na API, e os meias abertos do 4-4-2 e do 4-2-3-1 (aqui "Ponta") também.
Ou seja, o grid separa coisas que a API junta.

**O retrato de cada função** (mediana por 90, percentil dentro de todas as funções):
"""),
    py(r"""
METRICAS = ["gols_p90", "assistencias_p90", "chutes_p90", "passes_decisivos_p90", "passes_p90", "passes_certos_pct",
            "desarmes_padj", "interceptacoes_padj", "bloqueios_p90", "duelos_p90", "duelos_ganhos_pct", "dribles_tentados_p90",
            "dribles_certos_pct", "driblado_p90", "faltas_sofridas_p90", "faltas_cometidas_p90", "nota"]
ORDEM_F = ["Zagueiro", "Lateral/Ala", "Volante", "Meia", "Ponta", "Centroavante"]
campo = b[b.funcao.isin(ORDEM_F)]
med = campo.groupby("funcao", observed=True)[METRICAS].median().reindex(ORDEM_F)
rank = med.rank(pct=True)
fig, ax = plt.subplots(figsize=(12, 3.8))
im = ax.imshow(rank.values, cmap="Blues", aspect="auto", vmin=0, vmax=1)
ax.set_xticks(range(len(METRICAS))); ax.set_xticklabels([m.replace("_p90", "").replace("_padj", " (PAdj)").replace("_", " ") for m in METRICAS], rotation=40, ha="right")
ax.set_yticks(range(len(ORDEM_F))); ax.set_yticklabels(ORDEM_F)
for i in range(len(ORDEM_F)):
    for k in range(len(METRICAS)):
        v = med.values[i, k]
        ax.text(k, i, f"{v:.0f}" if v >= 10 else f"{v:.2f}", ha="center", va="center", fontsize=7,
                color="white" if rank.values[i, k] > 0.6 else "#202124")
ax.grid(False)
ax.set_title("Mediana por função (cor = qual função tem mais daquela métrica)")
salvar_figura(fig, "api_retrato_funcoes")
plt.show()
"""),
    md("""
Cada função tem a sua assinatura: zagueiro passa, intercepta, bloqueia e ganha duelo; volante desarma e comete falta; meia cria (passe decisivo);
ponta dribla e sofre falta; centroavante chuta e vive de duelo.
Por isso o perfil de um jogador é sempre comparado **com a própria função**.

## 6. Variáveis

As **17 métricas** do mapa acima formam o perfil. Para comparar ligas diferentes, cada métrica vira **percentil dentro da mesma liga,
temporada e função** (P90 = melhor que 90% dos pares). Só entram grupos com pelo menos 8 jogadores.
"""),
    py(r"""
def percentis(df):
    g = df.groupby(["liga_id", "temporada", "funcao"], observed=True)
    out = df.copy()
    out["pares"] = g.player_id.transform("size")
    for m in METRICAS:
        out[f"pct_{m}"] = g[m].rank(pct=True) * 100
    return out[out.pares >= 8]

P = percentis(campo)
PCT = [f"pct_{m}" for m in METRICAS]
P[PCT] = P[PCT].fillna(50)                      # métrica sem medida no grupo (ex.: passes não medidos) = mediana
print(f"{len(P):,} perfis em {P.groupby(['liga_id', 'temporada', 'funcao'], observed=True).ngroups} grupos de liga + temporada + função".replace(",", "."))
"""),
    md("""
## 7. Perfil x sorteio: ele reconhece o mesmo jogador?

Não existe "resposta certa" para gêmeo. Mas existe um teste: se o perfil mede o **estilo** do jogador, e não acaso,
o perfil dele em uma temporada deve ficar **perto do perfil dele mesmo** na temporada seguinte.
Para cada jogador com 900+ minutos em dois anos seguidos (mesma liga e função), ordeno todos os pares do ano seguinte pela distância.
**Sorteio:** o próprio jogador cairia, em média, no meio da fila (percentil 50).
"""),
    py(r"""
def distancia(a, B):
    return np.sqrt(((B - a) ** 2).mean(axis=1))      # distância média em pontos de percentil

res = []
for (liga, fun), g in P.groupby(["liga_id", "funcao"], observed=True):
    for ano in sorted(g.temporada.unique()):
        hoje, prox = g[g.temporada == ano], g[g.temporada == ano + 1]
        if len(prox) < 8:
            continue
        Bm = prox[PCT].to_numpy()
        for _, r in hoje[hoje.player_id.isin(prox.player_id)].iterrows():
            dist = distancia(r[PCT].to_numpy(dtype=float), Bm)
            eu = dist[(prox.player_id == r.player_id).to_numpy()][0]
            res.append({"funcao": fun, "liga": r.liga, "posicao_na_fila": 100 * (dist < eu).mean(), "pares": len(prox)})
res = pd.DataFrame(res)
top5 = (res.posicao_na_fila <= 5).mean()
print(f"{len(res):,} jogadores testados | posição mediana do próprio jogador na fila: {res.posicao_na_fila.median():.1f}% "
      f"(sorteio = 50%) | entre os 5% mais parecidos: {100 * top5:.0f}% (sorteio = 5%)".replace(",", "."))
res.groupby("funcao").posicao_na_fila.agg(jogadores="size", mediana="median").round(1).reindex(ORDEM_F)
"""),
    md("""
O perfil reconhece o próprio jogador muito melhor que o sorteio: ele aparece entre os mais parecidos consigo mesmo no ano seguinte,
mesmo mudando de companheiros, técnico e às vezes de time. É a prova de que as 17 métricas juntas capturam **estilo**, não ruído.

## 8. Estabilidade: quais métricas são estilo e quais são ruído

Correlação (Spearman) de cada métrica entre um ano e o seguinte, para o mesmo jogador. Perto de 1 = traço do jogador; perto de 0 = sorte do ano.
"""),
    py(r"""
pares_ano = P.merge(P, on=["player_id", "liga_id", "funcao"], suffixes=("", "_seg"))
pares_ano = pares_ano[pares_ano.temporada_seg == pares_ano.temporada + 1]
est = pd.Series({m: spearmanr(pares_ano[m], pares_ano[f"{m}_seg"], nan_policy="omit")[0] for m in METRICAS}).sort_values()
fig, ax = plt.subplots(figsize=(7, 5))
ax.barh([m.replace("_p90", "").replace("_padj", " (PAdj)").replace("_", " ") for m in est.index], est.values,
        color=np.where(est.values >= 0.5, AZUL, CINZA), height=0.65)
ax.axvline(0.5, color="#5f6368", linewidth=0.8, linestyle="--")
ax.set_xlabel("correlação de um ano para o outro (mesmo jogador)")
ax.set_title(f"Estabilidade das métricas ({len(pares_ano):,} pares de temporadas)".replace(",", "."))
salvar_figura(fig, "api_estabilidade_metricas")
plt.show()
"""),
    md("""
As métricas de **volume de ação** (dribles tentados, passes, duelos, passes decisivos, chutes) são as mais estáveis: dizem como o jogador joga.
As de **resultado** oscilam mais: gols (0,63), nota (0,50), assistências (0,47) e % de drible certo (0,33).
Para scouting, isso pesa: **um ano de muitos gols vale menos que um ano de muitos chutes**, porque os chutes se repetem e os gols nem tanto.
Exceção: % de passe certo é estável, em parte porque depende do estilo do time (muitos jogadores ficam no mesmo clube de um ano para o outro).

## 9. Resultado: gêmeos de jogadores do Artur (Botafogo 2024)

Para cada jogador-base, a busca roda nos perfis de **2025 e 2026** (Brasil e América do Sul), mesma função, até 25 anos, e devolve os mais parecidos.
"""),
    py(r"""
SUL = {"Brazil", "Argentina", "Chile", "Colombia", "Ecuador", "Paraguay", "Uruguay"}
base_bota = P[(P.time == "Botafogo") & (P.temporada == 2024) & (P.liga == "Serie A")]
alvos = P[P.temporada.isin([2025, 2026]) & P.pais.isin(SUL) & (P.idade_hoje <= 25)]

def gemeos(nome, n=6):
    r = base_bota[base_bota.jogador == nome].iloc[0]
    c = alvos[(alvos.funcao == r.funcao) & (alvos.player_id != r.player_id)].copy()
    c["distancia"] = distancia(r[PCT].to_numpy(dtype=float), c[PCT].to_numpy())
    c = c.sort_values("distancia").drop_duplicates("player_id").head(n)     # um jogador aparece uma vez (melhor temporada)
    c["parecido (%)"] = (100 - c.distancia).round(0)
    print(f"{nome} — {r.funcao}, {int(r.minutos)} min em 2024")
    return c[["jogador", "time", "liga", "temporada", "idade_hoje", "minutos", "parecido (%)"]].rename(columns={"idade_hoje": "idade"})

for nome in ["Luiz Henrique", "Marlon Freitas", "Cuiabano"]:
    display(gemeos(nome))
"""),
    md("""
"Parecido (%)" = 100 menos a distância média em pontos de percentil. 100 seria o mesmo perfil, métrica a métrica.

Curiosidade: entre os gêmeos do Cuiabano aparece o **Kaiki** (Cruzeiro 2025), o lateral que o Simonetti também comparou com o Lorenzo.

Como ler, com o pé no chão:
- gêmeo é **estilo dentro da própria liga**. Um P90 no Equador não é um P90 na Série A: o nível da liga não entra na conta;
- a lista é o **começo** do trabalho do analista (vídeo, contexto, saúde, preço), não o fim.

Comparação métrica a métrica do primeiro gêmeo do Luiz Henrique:
"""),
    py(r"""
r = base_bota[base_bota.jogador == "Luiz Henrique"].iloc[0]
g1 = gemeos("Luiz Henrique", 1).iloc[0]
alvo = alvos[(alvos.jogador == g1.jogador) & (alvos.temporada == g1.temporada) & (alvos.liga == g1.liga)].iloc[0]
rot = [m.replace("_p90", "").replace("_padj", " (PAdj)").replace("_", " ") for m in METRICAS]
y = np.arange(len(METRICAS))
fig, ax = plt.subplots(figsize=(7.5, 6))
ax.hlines(y, [min(a, b) for a, b in zip(r[PCT], alvo[PCT])], [max(a, b) for a, b in zip(r[PCT], alvo[PCT])], color="#dadce0", linewidth=3)
ax.scatter(r[PCT], y, color=AZUL, s=60, zorder=3, label=f"Luiz Henrique (Botafogo 2024)")
ax.scatter(alvo[PCT], y, color="#e8710a", s=60, zorder=3, label=f"{alvo.jogador} ({alvo.time} {alvo.temporada})")
ax.set_yticks(y); ax.set_yticklabels(rot); ax.set_xlim(0, 100); ax.set_xlabel("percentil na própria liga, temporada e função")
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=1, frameon=False)
salvar_figura(fig, "api_gemeo_luiz_henrique")
plt.show()
"""),
    md("""
## 10. Limites

- **Nível da liga:** percentil é relativo à própria liga. Falta um ajuste de força (por exemplo, quanto um jogador muda ao trocar de liga),
  que dá para medir com os próprios dados quando houver transferências suficientes entre as ligas coletadas.
- **A API não tem eventos espaciais:** sem xG por chute, sem passe progressivo, sem mapa de calor. O estilo aqui é "quanto e quão bem", não "onde".
- **Função pelo grid é heurística:** em 4-2-3-1 o meia aberto vira "Ponta"; um jogador que muda de função na temporada fica com a de mais minutos.
- **Temporada em andamento** (2026/27 na Europa) tem menos minutos e grupos menores.
- **Base sem estatística individual:** as ligas sub-20 e a Copinha vieram só com placar e escalação. Para garotos, o Passo 01 do projeto `Base_Copinha` segue sendo o caminho.
"""),
])


# ---------------------------------------------------------------- Passo 09
salvar("Passo_09_nivel_das_ligas.ipynb", [
    md("""
# Passo 09 — Nível das ligas: quanto vale um número no Equador comparado à Série A?

No Passo 08, cada jogador foi comparado **dentro da própria liga**. Isso mede estilo, mas esconde o nível: ser P90 no Equador não é ser P90 na Série A.
Aqui o nível é medido com os próprios dados: **jogadores que trocaram de liga**. Se o mesmo jogador, na mesma função, tem nota menor na Premier League
do que tinha na Série A, a diferença conta quanto a Premier é mais difícil.

| Etapa | Seção |
|---|---|
| 1. Dados | as trocas de liga |
| 2. Tratamento | mesma função, temporadas vizinhas, copas fora |
| 3. Nulos | % de drible certo sem drible |
| 4. Outliers | por que log nas contagens |
| 5. Exploração | Série A x Série B: os mesmos jogadores |
| 6. Modelo | uma regressão com um efeito por liga |
| 7. Modelo x sem ajuste | prever a liga nova melhora? métrica a métrica |
| 8. Incerteza | quanto confiar no nível de cada liga |
| 9. Resultado | a força das ligas e os gêmeos com nível ajustado |
| 10. Limites | |
"""),
    py(INICIO + r"""
import sys
sys.path.insert(0, str(D.parent / "scripts"))
import api_nivel_ligas as nl                       # o mesmo código do script (scripts\api_nivel_ligas.py)
from sklearn.linear_model import Ridge
AZUL, CINZA, LARANJA = "#1a73e8", "#9aa0a6", "#e8710a"
a = nl.carregar()
m = nl.pares(a)
fat = pd.read_csv(R.parent / "referencias" / "nivel_ligas_fatores.csv")
val = pd.read_csv(R.parent / "referencias" / "nivel_ligas_validacao.csv")
print(f"{len(a):,} perfis de liga".replace(",", ".") + f" (600+ min, sem goleiros) | {len(m)} trocas de liga na mesma função | {m.player_id.nunique()} jogadores")
"""),
    md("""
## 1. Dados

Uma **troca** é o mesmo jogador com 600+ minutos em duas ligas diferentes, na mesma temporada ou na seguinte.
"""),
    py(r"""
t = pd.crosstab(m.lg_a, m.lg_b).stack()
t = t[t > 0].sort_values(ascending=False).head(12).rename("trocas").reset_index()
t.columns = ["de", "para", "trocas"]
t
"""),
    md("""
A Série A está ligada a quase todas as ligas (direto ou por uma terceira), e é isso que permite pôr todas na mesma régua.

## 2. Tratamento

- **Copas fora** (Libertadores, Sul-Americana, Copa do Brasil): misturam times de ligas diferentes.
- **Mesma função** nas duas ligas: um ponta que vira lateral muda os números por causa da função, não da liga.
- **600 minutos** em cada liga (no Passo 08 eram 900): troca de liga é rara, e cada uma vale muito.
- **Temporadas vizinhas:** um ano a mais muda o jogador (idade, adaptação). O modelo tem um termo próprio para isso.

## 3. Nulos

Só o **% de drible certo** fica vazio, quando o jogador não tentou nenhum drible numa das ligas (131 trocas de 3.113). Essas saem só dessa métrica.

## 4. Outliers

Contagens por 90 são assimétricas: um centroavante faz 0,6 gol por 90, um zagueiro 0,03. Somar ou subtrair diferenças cruas daria
peso enorme a quem tem números grandes. Por isso as contagens entram em **log** e o efeito da liga vira um **multiplicador**
("na Premier o mesmo jogador chuta 15% menos"). Percentuais e nota entram em pontos.
"""),
    py(r"""
x = m[m.lg_a.isin(["Brazil | Serie B", "Brazil | Serie A"]) & m.lg_b.isin(["Brazil | Serie B", "Brazil | Serie A"])].copy()
x["sentido"] = np.where(x.lg_a == "Brazil | Serie B", "subiu (B → A)", "caiu (A → B)")
x["nota na B"] = np.where(x.lg_a == "Brazil | Serie B", x.nota_a, x.nota_b)
x["nota na A"] = np.where(x.lg_a == "Brazil | Serie B", x.nota_b, x.nota_a)
fig, ax = plt.subplots(figsize=(5.5, 5))
for s, cor in [("subiu (B → A)", AZUL), ("caiu (A → B)", LARANJA)]:
    z = x[x.sentido == s]
    ax.scatter(z["nota na A"], z["nota na B"], s=22, alpha=0.7, color=cor, label=f"{s}: {len(z)}")
lim = [6.2, 7.8]
ax.plot(lim, lim, color=CINZA, linestyle="--", linewidth=1)
ax.set_xlim(lim); ax.set_ylim(lim); ax.set_xlabel("nota média na Série A"); ax.set_ylabel("nota média na Série B")
ax.legend(frameon=False, loc="upper left")
salvar_figura(fig, "nivel_serie_a_b")
plt.show()
x["dif"] = x["nota na B"] - x["nota na A"]
print(f"Nota na B − nota na A, mesmo jogador (mediana): todos {x.dif.median():+.2f} ({len(x)}) | "
      + " | ".join(f"{s} {g.dif.median():+.2f} ({len(g)})" for s, g in x.groupby("sentido")))
"""),
    md("""
## 5. Exploração

O mesmo jogador tem nota maior na Série B nos dois sentidos, mas com tamanhos diferentes:
- **quem subiu** (azul): +0,15 de nota na B. Subiu justamente porque ia muito bem, então exagera a diferença;
- **quem caiu** (laranja): só +0,09. Muitos estavam em queda (idade, lesão, perda de espaço), e vários ficam abaixo da diagonal.

Isso é **viés de seleção**: ninguém troca de liga por sorteio. Olhar um sentido só engana (só os que subiram exagerariam a diferença).
Usar os dois sentidos juntos, mais o termo de "um ano a mais", compensa parte do viés.

## 6. Modelo

Para cada métrica, uma regressão com todas as 3.113 trocas ao mesmo tempo:

> mudança do jogador = efeito da liga nova − efeito da liga antiga + efeito de um ano a mais

A Série A do Brasil é a referência (efeito 0). Ligas com poucas trocas são puxadas para 0 (regressão Ridge), para não inventar nível com 6 casos.

## 7. Modelo x sem ajuste

Para validar, as trocas são divididas em 5 partes **por jogador**. O modelo aprende com 4 partes e prevê o número do jogador na liga nova na quinta.
O "modelo burro" supõe que nada muda ao trocar de liga.
"""),
    py(r"""
v = val.sort_values("% de erro a menos", ascending=False).copy()
fig, ax = plt.subplots(figsize=(7, 5))
ax.barh(v.metrica.str.replace("_p90", "").str.replace("_padj", " (PAdj)").str.replace("_", " "), v["% de erro a menos"],
        color=np.where(v["% de erro a menos"] >= 3, AZUL, CINZA), height=0.65)
ax.axvline(0, color="#5f6368", linewidth=0.8); ax.axvline(3, color=CINZA, linewidth=0.8, linestyle="--")
ax.invert_yaxis(); ax.set_xlabel("% de erro a menos ao prever a liga nova (azul = ajuste usado)")
salvar_figura(fig, "nivel_validacao")
plt.show()
AJUSTA = v[v["% de erro a menos"] >= 3].metrica.tolist()
print("Métricas que recebem ajuste de liga:", ", ".join(AJUSTA))
"""),
    md("""
Resultado honesto: **o ajuste não serve para tudo.**
- Ajuda em 9 métricas: quanto o jogador é **driblado**, quantos **duelos** disputa, a **nota**, a **% de passe certo**, os **dribles tentados**, os **chutes**, os **passes**, os **gols** e as **faltas cometidas**. Essas mudam de verdade com o nível da liga.
- Desarmes ficaram por pouco abaixo do corte (2,9%). Em assistências o ajuste não muda nada; em % de drible certo e bloqueios, **piora** a previsão. Mudam muito de um ano para o outro por outros motivos (seção 8 do Passo 08), e o efeito da liga se perde no ruído.

Regra adotada: só recebe ajuste a métrica em que ele reduz o erro em pelo menos 3%. As outras ficam como estão.

*Correção de 22/12/2026: a API não mediu passes certos na Série A antes de setembro de 2020 nem duelos de agosto a dezembro de 2019, e esses jogos entravam como zero. Agora ficam sem dado. O ganho em % de passe certo subiu de 4,8% para 7,8%, e desarmes, que passava raspando (3,3%), ficou de fora.*

## 8. Incerteza

Quanto confiar no nível de cada liga? Reamostragem (bootstrap): sorteia os jogadores com reposição 300 vezes e refaz o modelo da nota.
"""),
    py(r"""
ligas = [l for l in sorted(set(m.lg_a) | set(m.lg_b)) if l != nl.REFERENCIA]
rng = np.random.default_rng(0)
jog = m.player_id.unique()
boot = []
for _ in range(300):
    amostra = pd.DataFrame({"player_id": rng.choice(jog, len(jog))}).merge(m, on="player_id")
    r, _ok = nl.ajustar(amostra, "nota", ligas)
    boot.append(r.coef_[:-1])
boot = pd.DataFrame(boot, columns=ligas)
forca = fat[(fat.metrica == "nota") & (fat.liga != "(1 ano a mais)")].set_index("liga")
forca["de"] = [boot[l].quantile(0.05) if l in boot else 0 for l in forca.index]
forca["até"] = [boot[l].quantile(0.95) if l in boot else 0 for l in forca.index]
forca = forca.sort_values("efeito")
fig, ax = plt.subplots(figsize=(8, 6))
yy = np.arange(len(forca))
cores = np.where(forca.trocas >= 20, AZUL, CINZA)
ax.hlines(yy, forca["de"], forca["até"], color=cores, linewidth=2.5, alpha=0.5)
ax.scatter(forca.efeito, yy, color=cores, s=50, zorder=3)
ax.axvline(0, color="#5f6368", linewidth=0.8)
ax.set_yticks(yy); ax.set_yticklabels([f"{l.split(' | ')[1]} ({l.split(' | ')[0]})  {t}" for l, t in zip(forca.index, forca.trocas)], fontsize=9)
ax.set_xlabel("nota do mesmo jogador em relação à Série A (negativo = liga mais difícil)")
ax.set_title("Força das ligas: ponto = estimativa, traço = 90% de confiança, número = trocas (cinza: menos de 20)")
salvar_figura(fig, "nivel_forca_ligas")
plt.show()
"""),
    md("""
## 9. Resultado

**A força das ligas** saiu sem nenhuma opinião, só pelos números de quem trocou de liga. A ordem bate com o que o mercado diz:
Premier League no topo, depois Espanha, Itália, Alemanha e França, todas mais difíceis que a Série A. Portugal e Turquia ficam no nível da Série A;
Argentina, México e Arábia Saudita logo abaixo; MLS, Rússia e Bélgica um degrau abaixo; Série B, Holanda e Japão no mesmo patamar;
Colômbia, Equador, Chile e Peru bem abaixo. A Holanda abaixo da Série A surpreende: pode ser a nota da API, que infla em ligas de muito gol. Ligas em cinza têm poucas trocas e intervalo largo: o nível delas é chute educado.

**Gêmeos com nível ajustado.** Cada número do candidato vira "equivalente Série A" (nas métricas que passaram na seção 7) e o percentil é calculado
contra **todos** os jogadores da Série A de 2018 a 2026 na mesma função, não contra a liga dele.
"""),
    py(r"""
ef = fat.pivot_table(index="liga", columns="metrica", values="efeito")
METRICAS = nl.METRICAS
p = pd.read_parquet(D / "tratados" / "api_perfis_temporada.parquet")
p = p[(p.minutos >= 900) & p.funcao.notna() & ~p.liga.isin(nl.COPAS)].copy()
p["lg"] = p.pais.astype(str) + " | " + p.liga.astype(str)
p = p[p.lg.isin(ef.index)]
for mt in METRICAS:
    e = p.lg.map(ef[mt]).fillna(0) if mt in AJUSTA else 0
    p[f"eq_{mt}"] = nl.f_inv(mt, nl.f(mt, p[mt].astype(float)) - e)        # valor "como se fosse na Série A"
pool = p[p.lg == nl.REFERENCIA]

def pct_serie_a(df):
    out = df.copy()
    for mt in METRICAS:
        out[f"pa_{mt}"] = 50.0
        for fun, g in df.groupby("funcao", observed=True):
            ref = np.sort(pool[pool.funcao == fun][f"eq_{mt}"].dropna().to_numpy())
            out.loc[g.index, f"pa_{mt}"] = 100 * np.searchsorted(ref, g[f"eq_{mt}"].fillna(np.nanmedian(ref)).to_numpy()) / len(ref)
    return out

PA = [f"pa_{mt}" for mt in METRICAS]
SUL = {"Brazil", "Argentina", "Chile", "Colombia", "Ecuador", "Paraguay", "Uruguay"}
base = pct_serie_a(p[(p.time == "Botafogo") & (p.temporada == 2024) & (p.lg == nl.REFERENCIA)])
cand = pct_serie_a(p[p.temporada.isin([2025, 2026]) & p.pais.isin(SUL) & (p.idade_hoje <= 25)])

def gemeos_nivel(nome, n=6):
    r = base[base.jogador == nome].iloc[0]
    c = cand[(cand.funcao == r.funcao) & (cand.player_id != r.player_id)].copy()
    c["distancia"] = np.sqrt(((c[PA].to_numpy() - r[PA].to_numpy(dtype=float)) ** 2).mean(axis=1))
    c = c.sort_values("distancia").drop_duplicates("player_id").head(n)     # um jogador aparece uma vez (melhor temporada)
    c["parecido (%)"] = (100 - c.distancia).round(0)
    c["nível da liga (nota)"] = c.lg.map(ef["nota"]).round(2)
    print(f"{nome} — {r.funcao}")
    return c[["jogador", "time", "liga", "temporada", "idade_hoje", "minutos", "nível da liga (nota)", "parecido (%)"]].rename(columns={"idade_hoje": "idade"})

for nome in ["Luiz Henrique", "Marlon Freitas", "Cuiabano"]:
    display(gemeos_nivel(nome))
"""),
    md("""
Compare com o Passo 08. Com o nível ajustado, a lista passa a juntar **estilo e nível**. Para o Luiz Henrique, saem um argentino (Santino Andino)
e um colombiano (Dereck Moncada) e entram jogadores da Série A (Allan, Alysson): um jogador da Colômbia só aparece se,
depois do desconto da liga, os números dele ainda ficarem perto dos do jogador do Botafogo. A coluna "nível da liga" mostra o desconto aplicado na nota.

## 10. Limites

- **Ligas com poucas trocas** (Paraguai e Ucrânia, com menos de 10; Catar e Portugal 2ª divisão, com menos de 40) têm nível incerto; o Ridge as puxa para perto da Série A, o que pode **superestimar** ligas fracas pouco ligadas.
- **Quem troca de liga não é sorteado:** quem vai para a Europa costuma estar no auge, e quem volta, em queda. O termo "um ano a mais" absorve só parte disso.
- **Só 9 das 17 métricas passaram na validação.** As outras seguem sem ajuste: o percentil delas contra a Série A mistura estilo e nível sem correção.
- **Uma liga não tem um nível só:** o topo da Argentina é mais forte que o fundo da Série A. O efeito é a média da liga.
"""),
])


# ---------------------------------------------------------------- Passo 10
salvar("Passo_10_gemeos_posicoes_do_cruzeiro.ipynb", [
    md("""
# Passo 10 — Gêmeos para as posições que o Cruzeiro procura

A imprensa só cita três posições para janeiro de 2027: **lateral-direito, lateral-esquerdo e zagueiro** (meio e ataque, só com venda ou lesão).
Aqui o perfil do Artur Jorge em cada posição é montado com os jogadores que ele usou, e os candidatos são comparados com esse perfil
**depois do desconto de nível da liga** do Passo 09. Antes de buscar gêmeos, uma pergunta: **ele tem mesmo um padrão em cada posição**, ou se adapta ao elenco que encontra?

| Etapa | Seção |
|---|---|
| 1. Dados | perfis da API e as referências do Artur |
| 2. Tratamento | lado do lateral e do zagueiro pela escalação |
| 3. Nulos | quem fica sem lado |
| 4. Outliers | nomes repetidos, idades estranhas |
| 5. Exploração | o perfil do Artur em cada posição |
| 6. Modelo | distância ao perfil (vizinho mais próximo) |
| 7. Modelo x modelo burro | o padrão existe? referências x jogador qualquer da Série A |
| 8. Validação fora da amostra | o perfil do Braga e do Botafogo reconhece o Cruzeiro 2026? |
| 9. Resultado | as listas, os alvos da imprensa e os zagueiros um a um |
| 10. Limites | |
"""),
    py(INICIO + r"""
import sys
sys.path.insert(0, str(D.parent / "scripts"))
import api_gemeos_cruzeiro as g                    # o mesmo código do script (scripts\api_gemeos_cruzeiro.py)
import api_nivel_ligas as nl
AZUL, CINZA, LARANJA, VERDE = "#1a73e8", "#9aa0a6", "#e8710a", "#188038"
POS = ["Lateral-direito", "Lateral-esquerdo", "Zagueiro"]
p, ef, ajusta = g.carregar()
PA = [f"pa_{mt}" for mt in nl.METRICAS]
artur = pd.concat([p[(p.time == t) & (p.temporada == s)] for t, s in g.TIMES_ARTUR])
artur = artur[artur.posicao.notna()]
print(f"{len(p):,}".replace(",", ".") + " perfis de laterais e zagueiros (600+ min, ligas com nível medido)")
print("Métricas com desconto de liga:", ", ".join(g.NOMES[m] for m in ajusta))
"""),
    md("""
## 1. Dados

- **Perfis:** `api_perfis_temporada.parquet` (Passo 08), só laterais e zagueiros com 600+ minutos em ligas que têm nível medido no Passo 09.
- **Referências do Artur:** quem jogou 600+ minutos na posição no **Braga 2022 e 2023** (temporadas 22/23 e 23/24), no **Botafogo 2024** e no **Cruzeiro 2026**.
  O Al-Rayyan fica fora: o Catar tem poucas trocas de liga e o nível dele é incerto.
"""),
    py(r"""
artur.groupby(["posicao", "time", "temporada"]).agg(jogadores=("jogador", "nunique"), minutos=("minutos", "sum")).astype(int)
"""),
    md("""
## 2. Tratamento

A API não diz o lado do lateral. O lado vem da **coluna do grid** da escalação: coluna 1 = esquerda, última coluna = direita.
Conferido com laterais conhecidos:
"""),
    py(r"""
e = pd.read_parquet(g.ap.API / "escalacoes.parquet")
e = e[e.titular & e.grid.notna() & e.grid.str.startswith("2:")]
conferir = {"Kaiki": "esquerda", "Cuiabano": "esquerda", "Alex Telles": "esquerda", "Fagner": "direita", "Vitinho": "direita"}
linhas = []
for nome, lado in conferir.items():
    ids = p[p.jogador == nome].player_id.unique()
    col = e[e.player_id.isin(ids)].grid.str.split(":").str[1].astype(int)
    linhas.append({"jogador": nome, "lado conhecido": lado, "jogos na linha de defesa": len(col),
                   "coluna mais comum": int(col.mode()[0]), "% nessa coluna": round(100 * (col == col.mode()[0]).mean())})
pd.DataFrame(linhas)
"""),
    md("""
Kaiki, Cuiabano e Alex Telles na coluna 1; Fagner e Vitinho na 4 (a última de uma linha de 4). Para o **zagueiro**, a coluna antes do meio é o lado esquerdo.
Bate com os prints do Simonetti: Jonathan Jesus e Villalba esquerdos, Fabrício Bruno e João Marcelo direitos.

Cada jogador-temporada fica com o lado em que mais jogou (50% ou mais na esquerda = lateral-esquerdo).

## 3. Nulos
"""),
    py(r"""
pd.DataFrame({
    "laterais sem lado": [int(((p.funcao == "Lateral/Ala") & p.posicao.isna()).sum()), int((p.funcao == "Lateral/Ala").sum())],
    "zagueiros sem lado": [int(((p.funcao == "Zagueiro") & p.lado_zagueiro.isna()).sum()), int((p.funcao == "Zagueiro").sum())],
}, index=["sem lado", "total"])
"""),
    md("""
Todo lateral tem lado. Os zagueiros sem lado são os **centrais de um trio** (coluna do meio): eles entram nas listas de zagueiro, só sem o rótulo de lado.
Nas métricas, os vazios (% de drible certo de quem não driblou) recebem a mediana da posição, como no Passo 09, para não pesar nem a favor nem contra.

## 4. Outliers

O nome não identifica o jogador: a API tem **três Vitão** em 2025-2026. Tudo é feito pelo `player_id`.
"""),
    py(r"""
p[p.jogador.isin(["Vitão", "Vitinho"]) & p.temporada.isin([2025, 2026])][["jogador", "player_id", "time", "temporada", "nascimento", "posicao", "minutos"]]
"""),
    md("""
O Vitão de 18 anos do Atlético-MG (nascido em 2008) não é o ex-Internacional, nascido em 2000. Sem o `player_id`, os dois seriam somados.
Os percentis vão de 0 a 100 por construção, então não há valor extremo depois dessa etapa; os extremos brutos (poucos minutos) já saíram com o corte de 600 e 900 minutos.

## 5. Exploração: o perfil do Artur em cada posição

Média dos percentis (equivalente Série A) dos jogadores que ele usou, **pesada pelos minutos**. 50 = mediana da Série A na função.
"""),
    py(r"""
perfil = {}
for pos in POS:
    r = artur[artur.posicao == pos]
    w = r.minutos.to_numpy(dtype=float)
    perfil[pos] = (r[PA].to_numpy() * w[:, None]).sum(0) / w.sum()
tab = pd.DataFrame(perfil, index=[g.NOMES[m] for m in nl.METRICAS]).round(0).astype(int)

fig, ax = plt.subplots(figsize=(7, 6.5))
sns.heatmap(tab, annot=True, fmt="d", cmap="RdBu_r", center=50, vmin=0, vmax=100, cbar_kws={"label": "percentil na Série A (50 = mediana)"}, ax=ax)
ax.set_title("Perfil do Artur Jorge por posição (percentil equivalente Série A)")
ax.set_ylabel(""); ax.grid(False)
salvar_figura(fig, "gemeos_perfil_artur")
plt.show()
"""),
    md("""
- **Lateral-direito:** passes decisivos (P74) e desarmes (P73) acima da mediana, gols bem abaixo (P9). Um lateral que cria e marca, não que finaliza.
- **Lateral-esquerdo:** o mais agressivo sem a bola: desarmes P82, faltas cometidas P75, duelos P69; e ainda cria (passes decisivos P69).
- **Zagueiro:** muitos passes (P87), passe certo (P65) e interceptações (P65). Fora isso, perto ou abaixo da mediana.

## 6. Modelo

Vizinho mais próximo, sem treino: a **distância** de um candidato ao perfil é a raiz da média dos quadrados das diferenças de percentil nas 17 métricas.
"Parecido (%)" = 100 − distância. Cada jogador aparece uma vez (a temporada mais parecida).

## 7. Modelo x modelo burro: o padrão existe?

Se o Artur escolhe sempre o mesmo tipo, os jogadores que ele usou devem ficar **mais perto do perfil** do que um jogador qualquer da Série A na mesma posição.
Para ser justo, cada referência é medida contra o perfil feito **sem ela** (senão ela puxa o perfil para si).
"""),
    py(r"""
pool = p[(p.lg == nl.REFERENCIA) & (p.minutos >= 900) & p.posicao.notna()]
padrao, dist = [], {}
for pos in POS:
    r = artur[artur.posicao == pos].reset_index(drop=True)
    d_ref = []
    for i in range(len(r)):
        o = r.drop(i); w = o.minutos.to_numpy(dtype=float)
        a = (o[PA].to_numpy() * w[:, None]).sum(0) / w.sum()
        d_ref.append(np.sqrt(((r.loc[i, PA].to_numpy(dtype=float) - a) ** 2).mean()))
    q = pool[(pool.posicao == pos) & ~pool.player_id.isin(r.player_id)]
    d_q = np.sqrt(((q[PA].to_numpy() - perfil[pos]) ** 2).mean(axis=1))
    dist[pos] = (np.array(d_ref), d_q)
    padrao.append({"posição": pos, "referências": len(r), "distância das referências (mediana)": round(float(np.median(d_ref)), 1),
                   "distância de um jogador da Série A (mediana)": round(float(np.median(d_q)), 1),
                   "% da Série A mais perto que a referência típica": round(100 * float((d_q < np.median(d_ref)).mean()))})
padrao = pd.DataFrame(padrao)

fig, axs = plt.subplots(1, 3, figsize=(11, 4), sharey=True, layout="constrained")
for ax, pos in zip(axs, POS):
    d_ref, d_q = dist[pos]
    ax.hist(d_q, bins=np.arange(10, 52, 2), color=CINZA, alpha=0.7, density=True, label="jogador qualquer da Série A")
    for j, x in enumerate(d_ref):
        ax.axvline(x, color=AZUL, alpha=0.5, linewidth=1, label="cada referência" if j == 0 else None)
    ax.axvline(np.median(d_ref), color=AZUL, linewidth=3, label="referências do Artur (mediana)")
    ax.set_title(pos); ax.grid(False)
axs[0].set_ylabel("densidade"); axs[2].legend(fontsize=8, loc="upper right")
fig.supxlabel("distância ao perfil do Artur na posição (menor = mais parecido)")
fig.suptitle("Os jogadores que o Artur usa ficam mais perto do perfil do que um jogador qualquer?")
salvar_figura(fig, "gemeos_padrao_por_posicao")
plt.show()
padrao
"""),
    md("""
A resposta muda com a posição:

- **Lateral-direito: padrão claro.** Só 12% dos laterais-direitos da Série A ficam mais perto do perfil do que a referência típica. Ele escolhe o mesmo tipo.
- **Lateral-esquerdo e zagueiro: sem padrão claro** (41% nos dois; o acaso seria 50%). Os jogadores dele variam quase tanto quanto os da Série A inteira.
  Para zagueiro, com 14 referências de tipos diferentes, um "perfil médio" descreve mal cada um deles. Por isso a busca é **um a um** (seção 9).

Isso responde a pergunta do projeto (estilo fixo ou adaptação?) **por posição**: no lateral-direito, estilo fixo; no lateral-esquerdo e no zagueiro, ele trabalha mais com o que tem.

*Este número é sensível à base: o zagueiro já deu 53%, 37% e agora 41% (22/12, com os jogos que a API não mediu fora da conta). O lateral-direito ficou entre 6% e 12% em todas as versões. Só a conclusão do lateral-direito é firme.*

## 8. Validação fora da amostra

Teste mais duro: montar o perfil **só com Braga e Botafogo** e ver onde caem os jogadores que ele escalou no **Cruzeiro 2026**,
entre todos da Série A 2026 na mesma posição (0% = o mais parecido, 50% = no meio, igual ao acaso).
"""),
    py(r"""
pre = pd.concat([p[(p.time == t) & (p.temporada == s)] for t, s in g.TIMES_ARTUR[:3]])
s26 = p[(p.lg == nl.REFERENCIA) & (p.temporada == 2026) & (p.minutos >= 600)]
fora = []
for pos in POS:
    r = pre[pre.posicao == pos]; w = r.minutos.to_numpy(dtype=float)
    a = (r[PA].to_numpy() * w[:, None]).sum(0) / w.sum()
    q = s26[s26.posicao == pos].copy()
    q["posição no ranking (%)"] = (100 * np.sqrt(((q[PA].to_numpy() - a) ** 2).mean(axis=1)).argsort().argsort() / (len(q) - 1)).round(0)
    x = q[q.time == "Cruzeiro"][["jogador", "minutos", "posição no ranking (%)"]].assign(posição=pos, de=len(q))
    fora.append(x)
fora = pd.concat(fora)[["posição", "jogador", "minutos", "posição no ranking (%)", "de"]]
print("Mediana dos jogadores do Cruzeiro 2026:", fora["posição no ranking (%)"].median(), "% (acaso = 50%)")
fora
"""),
    md("""
O perfil do Braga e do Botafogo põe o **Fagner entre os 3% mais parecidos** de 38 laterais-direitos da Série A 2026 e o **Fabrício Bruno em 8%** dos 85 zagueiros.
Os laterais restantes ficam entre 26% e 41%, e dois zagueiros mais para o fim (Villalba 64%, João Marcelo 71%). A mediana (34%) fica abaixo de 50%: o perfil reconhece os jogadores que ele escalou **melhor que o acaso, mas sem folga**.
Cuidado: Fagner, William, Kaiki e Fabrício Bruno **já estavam** no Cruzeiro. Ele os escalou, mas não os escolheu no mercado.

## 9. Resultado

### Laterais: os mais parecidos com o perfil

Candidatos de 2025 e 2026, 900+ min, até 28 anos, América do Sul e Portugal, fora do Cruzeiro.
"Parecido" mistura estilo e nível; a **nota equivalente Série A** fica ao lado para separar o "igual" do "bom".
"""),
    py(r"""
cand = p[p.temporada.isin([2025, 2026]) & (p.minutos >= 900) & p.pais.isin(g.PAISES)
         & (p.idade_hoje <= g.IDADE_MAX) & (p.time != "Cruzeiro") & p.posicao.notna()]

def lista(pos, alvo=None):
    c = cand[cand.posicao == pos].copy()
    c["distancia"] = np.sqrt(((c[PA].to_numpy() - (perfil[pos] if alvo is None else alvo)) ** 2).mean(axis=1))
    c = c.sort_values("distancia").drop_duplicates("player_id").reset_index(drop=True)
    c["ranking"] = c.index + 1
    c["parecido (%)"] = (100 - c.distancia).round(0)
    c["nota (percentil)"] = c.pa_nota.round(0)
    c["idade"] = c.idade_hoje.round(1)
    return c

COLS = ["ranking", "jogador", "time", "liga", "temporada", "idade", "minutos", "nivel_nota", "parecido (%)", "nota (percentil)"]
listas = {pos: lista(pos) for pos in POS}
for pos in POS[:2]:
    print(pos, f"({len(listas[pos])} candidatos)")
    display(listas[pos][COLS].head(10).rename(columns={"nivel_nota": "nível da liga (nota)"}))
"""),
    py(r"""
fig, axs = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True, layout="constrained")
for ax, pos in zip(axs, POS[:2]):
    c = listas[pos]
    ax.scatter(c["parecido (%)"], c["nota (percentil)"], s=14, color=CINZA, alpha=0.6)
    top = c.head(8)
    ax.scatter(top["parecido (%)"], top["nota (percentil)"], s=30, color=AZUL, label="8 mais parecidos")
    for _, l in top.iterrows():
        ax.annotate(l.jogador, (l["parecido (%)"], l["nota (percentil)"]), fontsize=7, xytext=(3, 2), textcoords="offset points")
    for nome, time in g.ALVOS_IMPRENSA.items():
        x = c[(c.jogador == nome) & (c.time == time)]
        if len(x) and x.index[0] not in top.index:
            ax.annotate(nome, (x["parecido (%)"].iloc[0], x["nota (percentil)"].iloc[0]), fontsize=8, color=LARANJA, xytext=(4, -10), textcoords="offset points")
        if len(x):
            ax.scatter(x["parecido (%)"], x["nota (percentil)"], s=60, color=LARANJA, marker="D", zorder=3, label=f"alvo da imprensa: {nome}")
    ax.axhline(50, color=CINZA, linewidth=0.8, linestyle="--")
    ax.set_title(pos); ax.set_xlabel("parecido com o perfil do Artur (%)")
    ax.legend(fontsize=7, loc="lower left")
axs[0].set_ylabel("nota equivalente Série A (percentil)")
fig.suptitle("Parecido com o perfil (estilo + nível) x nota: o canto de cima à direita é o 'igual e bom'")
salvar_figura(fig, "gemeos_laterais_mapa")
plt.show()
"""),
    md("""
### Os alvos da imprensa
"""),
    py(r"""
alvos = []
for nome, time in g.ALVOS_IMPRENSA.items():
    for pos in POS[:2]:
        x = listas[pos][(listas[pos].jogador == nome) & (listas[pos].time == time)]
        for _, l in x.iterrows():
            alvos.append({"alvo": nome, "posição": pos, "ranking": f"{l.ranking} de {len(listas[pos])}", "liga": l.liga,
                          "temporada": l.temporada, "parecido (%)": l["parecido (%)"], "nota (percentil)": l["nota (percentil)"]})
# Vitinho jogou no Botafogo 2024 e entra no perfil: refazer sem ele
r = artur[(artur.posicao == "Lateral-direito") & (artur.jogador != "Vitinho")]; w = r.minutos.to_numpy(dtype=float)
sem = lista("Lateral-direito", (r[PA].to_numpy() * w[:, None]).sum(0) / w.sum())
v = sem[sem.jogador == "Vitinho"].iloc[0]
alvos.append({"alvo": "Vitinho (perfil sem ele)", "posição": "Lateral-direito", "ranking": f"{v.ranking} de {len(sem)}", "liga": v.liga,
              "temporada": v.temporada, "parecido (%)": v["parecido (%)"], "nota (percentil)": v["nota (percentil)"]})
pd.DataFrame(alvos)
"""),
    py(r"""
lor = listas["Lateral-esquerdo"]; lor = lor[(lor.jogador == "Lorenzo") & (lor.time == "Cuiaba")].iloc[0]
dif = pd.DataFrame({"Lorenzo": lor[PA].astype(float).to_numpy(), "perfil do Artur": perfil["Lateral-esquerdo"]},
                   index=[g.NOMES[m] for m in nl.METRICAS]).round(0)
dif = dif.assign(diferença=dif.Lorenzo - dif["perfil do Artur"]).sort_values("diferença")

fig, ax = plt.subplots(figsize=(7, 5.5))
y = np.arange(len(dif))
ax.hlines(y, dif["perfil do Artur"], dif.Lorenzo, color=CINZA, linewidth=2)
ax.scatter(dif["perfil do Artur"], y, color=AZUL, s=45, label="perfil do lateral-esquerdo do Artur", zorder=3)
ax.scatter(dif.Lorenzo, y, color=LARANJA, s=45, label="Lorenzo (Série B 2026, com desconto da liga)", zorder=3)
ax.set_yticks(y, dif.index); ax.axvline(50, color=CINZA, linewidth=0.8, linestyle="--")
ax.set_xlim(0, 100); ax.set_xlabel("percentil equivalente Série A")
ax.legend(fontsize=8, loc="upper left"); ax.set_title("Lorenzo x o lateral-esquerdo que o Artur usa")
salvar_figura(fig, "gemeos_lorenzo_x_perfil")
plt.show()
"""),
    md("""
- **Vitinho** é o 4º de 151 laterais-direitos e continua 4º quando sai do perfil: o resultado não é ele parecido consigo mesmo.
  A nota equivalente (P69) diz que, além de igual, ele está acima da mediana da Série A.
- **Lorenzo** fica na parte de baixo da lista (84º de 134). Depois do desconto da Série B, a nota cai para P23, e o estilo é outro: **dribla e chuta muito mais** que o lateral-esquerdo do Artur
  e **participa menos** (passes P12, interceptações P11, nenhuma assistência). É o retrato de uma temporada de Série B aos 19 anos, não um veredito sobre o potencial.

### Zagueiros: um a um

Como não há padrão claro de zagueiro, cada zagueiro do Cruzeiro 2026 ganha a própria lista de gêmeos (útil se um deles sair, como o Jonathan Jesus).
"""),
    py(r"""
for _, r in artur[(artur.posicao == "Zagueiro") & (artur.time == "Cruzeiro")].iterrows():
    c = lista("Zagueiro", r[PA].to_numpy(dtype=float))
    c = c[c.player_id != r.player_id].head(6)
    print(f"{r.jogador} (zagueiro {r.lado_zagueiro})")
    display(c[["jogador", "time", "liga", "temporada", "idade", "lado_zagueiro", "parecido (%)", "nota (percentil)"]].rename(columns={"lado_zagueiro": "lado"}))
"""),
    md("""
A planilha `relatorios/gemeos_cruzeiro.xlsx` (gerada por `scripts/api_gemeos_cruzeiro.py`) tem as listas completas, o perfil, as referências e este teste de padrão.

## 10. Limites

- **Poucas referências por posição** (8 a 14 jogadores-temporada). Um jogador com muitos minutos pesa muito no perfil.
- **Escalar não é escolher:** no Cruzeiro 2026 e no Botafogo 2024 ele herdou boa parte do elenco. O perfil mistura o que ele quer com o que ele tinha.
- **"Parecido" não é "melhor":** um lateral idêntico ao perfil numa liga fraca pode ter nota baixa. Leia sempre as duas colunas juntas.
- **Só dados com bola** (API-Football): nada de posicionamento, cobertura ou pressão sem bola, o ponto cego dos zagueiros discutido na aula.
- **Lado pela escalação inicial:** uma troca de lado durante o jogo não aparece.
- Não é recomendação de contratação: é a lista curta para o olho do analista (vídeo, contexto, custo).
"""),
])

# ---------------------------------------------------------------- Passo 11
salvar("Passo_11_contratacoes_do_mercado_serie_a_b.ipynb", [
    md("""
# Passo 11 — Contratações de toda a Série A e B: o que antecipa quem vira titular?

**Pergunta:** olhando só o que se sabia **antes** da chegada (idade, posição, de onde veio, se era titular, minutos, nota),
dá para antecipar quais contratações viram titular no novo clube?

**Por que este passo existe:** no Passo 05, 25 contratações do Cruzeiro (5 sucessos) não deram sinal nenhum. Aqui a amostra vira o mercado:
todas as chegadas a clubes da Série A e B que estão na API-Football (Série A desde 2018, Série B desde 2020).

| Etapa | Seção |
|---|---|
| 1. Coleta | de onde vêm os jogos e as escalações |
| 2. Tratamento | o que conta como contratação; o erro de lados trocados da API |
| 3. Regra de sucesso | titular em 40%+ dos jogos em 12 meses, e se ela bate com o veredito do Felipe |
| 4. Nulos | vazio aqui é informação (liga sem estatística) |
| 5. Outliers | |
| 6. Exploração | degrau, origem, mês e idade |
| 7. Modelo x modelos simples | validação no tempo: treino 2018–2023, teste 2024–2025 |
| 7b. Três sinais a mais | nível da liga de origem, força do clube, concorrência na posição: ajudam? |
| 7c. Posição fina pelo grid | 7 funções (zagueiro, lateral, volante, meia, ponta, centroavante, goleiro): ajudam? |
| 7d. Lesões antes da chegada | só onde a API tem lesões (Série A desde 06/2024): ajudam? |
| 7e. Encaixe de estilo | o contratado joga parecido com os titulares da função no clube? É melhor que eles? |
| 8. É sorte? | teste de permutação |
| 9. Resultado | as chegadas de 2026 (ainda cedo), com o Cruzeiro em destaque |
| 10. Limites | |
"""),
    py(INICIO + r"""
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

AZUL, CINZA, VERDE = "#1a73e8", "#9aa0a6", "#2e7d32"
d = pd.read_parquet(D / "tratados" / "contratacoes_mercado.parquet")      # gerado por scripts\api_contratacoes_mercado.py
d["ano"] = d.chegada.dt.year; d["mes"] = d.chegada.dt.month
print(f"{len(d):,} chegadas a clubes da Série A/B | {d.clube.nunique()} clubes | de {d.chegada.min():%m/%Y} a {d.chegada.max():%m/%Y}".replace(",", "."))
"""),
    md("""
## 1. Coleta

Tudo vem da API-Football (plano pago, uso próprio): jogos, escalações (titular e banco) e estatísticas por jogador em cada jogo.
Estaduais (janeiro a abril) **não** estão na base. Ligas de base (sub-20, sub-17, Copinha) ficam fora daqui.
"""),
    py(r"""
p = pd.read_parquet(D / "api_football" / "partidas.parquet")
cob = p[p.status.isin(["FT", "AET", "PEN"])].groupby(["pais", "liga", "temporada"]).size().unstack(fill_value=0)
cob[cob.sum(axis=1) > 300].loc[lambda t: ~t.index.get_level_values("liga").str.contains("U1|U2|Youth|Primavera|Revelação|Júniores|Division One")]
"""),
    md("""
**Leitura:** a Série A está desde 2018 e a Série B desde 2020; sul-americanos, Europa, MLS, Turquia e outros mercados desde 2022.
Por isso as chegadas de antes de 2022 quase só têm histórico quando vêm da Série A ou B.
"""),
    md("""
## 2. Tratamento

- **Contratação** = primeira aparição do jogador (titular ou banco) por um clube da Série A/B, sendo que a aparição anterior dele foi por **outro** clube, há no máximo 400 dias.
- Ficam **fora do modelo**: quem aparece pela 1ª vez na base (veio da base do clube ou de liga não coletada), quem tem lacuna de mais de 400 dias e quem volta ao próprio clube (fim de empréstimo).
- **Erro da API achado e corrigido:** em 78 lados de jogo (ex.: Copa do Brasil 2025, oitavas) a API devolve as escalações com os times trocados.
  Antes da correção, isso criava centenas de "contratações" falsas de 1 jogo (Matheus Cunha "do Flamengo para o Atlético", por exemplo).
  Regra: se mais da metade dos jogadores de um lado tem o **adversário** como clube principal na temporada, o lado é trocado.
"""),
    py(r"""
display(d.situacao.value_counts().rename("chegadas").to_frame())
m = d[d.situacao.eq("contratação")].copy()
print(f"Contratações: {len(m):,} | com 12 meses de dados depois da chegada: {m.janela_completa.sum():,} | ainda cedo (chegaram há menos de 12 meses): {(~m.janela_completa).sum():,}".replace(",", "."))
print("Só 1 jogo pelo novo clube (depois da correção):", f"{(m.relacionado_depois <= 1).mean():.1%}")
"""),
    md("""
## 3. Regra de sucesso

**Sucesso** = nos 365 dias depois da chegada, foi **titular em pelo menos 40%** dos jogos do clube que estão na base.
Sair do clube antes conta como não-sucesso. É uma regra objetiva, que vale para qualquer clube, no lugar do veredito manual.

**A regra bate com o olhar do Felipe?** Teste nas contratações do Cruzeiro que ele avaliou e que já têm 12 meses:
"""),
    py(r"""
import unicodedata
def chave(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn").replace(".", "").split()[-1]
v = ler("ritmo_jogadores.csv")[["Jogador", "Seu veredito"]].dropna().merge(ler("contratacoes_cruzeiro_pedrinho.csv")[["Jogador", "Chegada"]], on="Jogador")
cz = d[d.clube.eq("Cruzeiro") & (d.chegada >= "2024-04-29") & d.janela_completa].copy()
cz["k"] = cz.jogador.map(chave); v["k"] = v.Jogador.map(chave)
x = v.merge(cz[["k", "chegada", "pct_titular_depois", "sucesso", "situacao"]], on="k")
x = x[(x.chegada - pd.to_datetime(x.Chegada)).dt.days.abs() <= 150].drop_duplicates("Jogador")   # sobrenome + data de chegada (evita homônimos)
x = x[x["Seu veredito"].isin(["Sucesso", "Meio-termo", "Fracasso"])]
x["Regra"] = np.where(x.sucesso.eq(1), "Sucesso pela regra", "Não")
display(pd.crosstab(x["Seu veredito"], x.Regra).reindex(["Sucesso", "Meio-termo", "Fracasso"]))
fig, ax = plt.subplots(figsize=(11, 6.5))
pontos_com_nomes(ax, x.assign(pct=x.pct_titular_depois), "Seu veredito", "pct", ["Fracasso", "Meio-termo", "Sucesso"],
                 {k: CORES[k] for k in ["Fracasso", "Meio-termo", "Sucesso"]}, tamanho=60, fonte=8)
ax.axhline(0.40, ls="--", c="gray", lw=1); ax.text(-0.7, 0.41, "corte da regra: 40%", fontsize=8, color="gray")
ax.yaxis.set_major_formatter(PercentFormatter(1)); ax.set_xlabel("Veredito do Felipe")
ax.set_ylabel("% dos jogos do Cruzeiro como titular (12 meses após chegar)")
ax.set_title("A regra objetiva x o veredito do Felipe (contratações do Cruzeiro com 12 meses)")
salvar_figura(fig, "mercado_regra_x_veredito")
plt.show()
"""),
    md("""
**Leitura:** a regra **nunca** chama de sucesso um Fracasso do Felipe e **nunca** chama de fracasso um Sucesso dele. Os Meio-termos se dividem
(Cássio, Matheus Henrique e Wanderson passam do corte; Gabigol, Fagner e Bolasie não). Ou seja: a regra mede "virou titular", e o veredito
do Felipe também pesa custo, idade e desempenho. Para o mercado inteiro, "virou titular" é a régua possível e honesta.
"""),
    md("""
## 4. Nulos

Aqui o vazio **é informação**: falta nota e minutos quando o jogador veio de uma liga sem estatística por jogador na API (Série C, estaduais, Copa do Brasil de times pequenos).
Esse "vazio" é conhecido **antes** da chegada, então pode entrar no modelo como sinal (coluna `sem_stats_antes`), sem vazamento.
"""),
    py(r"""
mc = m[m.janela_completa].copy()
linhas = []
for c in ["nota_antes", "minutos_antes", "gols_p90_antes", "pct_titular_antes", "idade_chegada"]:
    linhas.append({"coluna": c, "% vazio": round(100 * mc[c].isna().mean(), 1),
                   "sucesso quando vazio (%)": round(100 * mc[mc[c].isna()].sucesso.mean(), 1),
                   "sucesso quando preenchido (%)": round(100 * mc[mc[c].notna()].sucesso.mean(), 1)})
pd.DataFrame(linhas)
"""),
    md("""
**Leitura:** quem chega sem estatística vira titular menos (22% x 33%). Gols e assistências por 90 só são calculados com 270+ minutos (abaixo disso, 1 gol vira 1,0 por 90).
"""),
    md("## 5. Outliers"),
    py(r"""
cols = ["idade_chegada", "pct_titular_antes", "minutos_antes", "nota_antes", "gols_p90_antes", "assist_p90_antes", "passes_decisivos_p90_antes"]
display(mc[cols].describe(percentiles=[.01, .5, .99]).round(2))
mc.loc[mc.pct_titular_antes.gt(1), "pct_titular_antes"] = 1          # titular no clube anterior acima de 100%: jogos fora da base no denominador
print("Nota abaixo de 5,5 (poucos minutos):", int((mc.nota_antes < 5.5).sum()), "| idade acima de 38:", ", ".join(mc[mc.idade_chegada > 38].jogador.unique()))
"""),
    md("""
Nada impossível. Notas muito baixas vêm de jogadores com poucos minutos (a média fica instável); a nota é ponderada por minutos para reduzir isso.
"""),
    md("## 6. Exploração"),
    py(r"""
fig, eixos = plt.subplots(2, 2, figsize=(14, 9), layout="constrained")
base = mc.sucesso.mean()
for ax, (col, titulo) in zip(eixos.flat, [("degrau", "De onde para onde (A = Série A, B = Série B)"), ("liga_origem", "Liga de origem"),
                                          ("mes", "Mês da chegada"), ("faixa_idade", "Idade na chegada")]):
    if col == "faixa_idade":
        mc["faixa_idade"] = pd.cut(mc.idade_chegada, [0, 21, 24, 27, 30, 33, 50], labels=["até 21", "22-24", "25-27", "28-30", "31-33", "34+"])
    t = mc.groupby(col, observed=True).sucesso.agg(["mean", "size"])
    t = t[t["size"] >= 15]
    ax.bar(t.index.astype(str), t["mean"], color=AZUL)
    for i, (mu, n) in enumerate(zip(t["mean"], t["size"])):
        ax.text(i, mu + 0.01, f"{mu:.0%}\n(n={n})", ha="center", fontsize=8)
    ax.axhline(base, ls="--", c="gray", lw=1); ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set_title(titulo); ax.set_ylim(0, max(0.6, t["mean"].max() + 0.1)); ax.tick_params(axis="x", rotation=20)
fig.suptitle(f"% que virou titular (40%+ dos jogos em 12 meses); tracejado = média ({base:.0%}). Grupos com menos de 15 ficam fora")
salvar_figura(fig, "mercado_exploracao")
plt.show()
"""),
    md("""
**Leitura:**
- Quem sobe da Série B para a A vira titular bem menos (25%) do que quem troca de clube dentro da Série A (38%).
- Chegadas de fevereiro a abril (começo da temporada) dão mais certo (36% a 40%); quem chega em setembro e outubro vira titular bem menos (17% a 19%): muitas vezes é reposição ou aposta.
- Idade: até 21 anos só 14% vira titular; de 25 a 33 fica perto de 35%; acima de 34, 43%. O veterano que um clube contrata já chega para jogar (senão não viria).
- Quem vem das 5 grandes ligas da Europa vira titular mais (47%, n=64): costuma ser repatriado com status de titular.
"""),
    md("""
## 7. Modelo x modelos simples (validação no tempo)

Treino com as chegadas de **2018 a 2023** e teste com **2024 e 2025** (o modelo nunca vê o teste). Comparo com regras de uma variável só:
"""),
    py(r"""
med_pos = mc.groupby("posicao").concorrentes_titulares.median()          # titulares "normais" por posição (sem olhar o desfecho)
def matriz(t, extras=("conc",)):
    X = t[["idade_chegada", "pct_titular_antes", "minutos_antes", "nota_antes", "gols_p90_antes", "assist_p90_antes", "passes_decisivos_p90_antes"]].copy()
    X["pct_titular_antes"] = X.pct_titular_antes.clip(upper=1)
    X["idade2"] = (t.idade_chegada - 26) ** 2
    X["inicio_temporada"] = t.chegada.dt.month.le(4).astype(int)
    X["sem_stats_antes"] = t.nota_antes.isna().astype(int)
    dum = pd.get_dummies(t[["posicao", "liga_origem", "divisao_destino"]].fillna("?"), dtype=float)
    X = pd.concat([X, dum], axis=1)
    if "nivel" in extras:
        X["nivel_liga_origem"] = -t.inflacao_nota_origem; X["nota_ajustada_antes"] = t.nota_ajustada_antes
    if "forca" in extras:
        X["ppg_destino_ant"] = t.ppg_destino_ant; X["destino_na_A_ant"] = t.destino_na_A_ant
    if "conc" in extras:
        X["concorrentes_acima_do_normal"] = t.concorrentes_titulares - t.posicao.map(med_pos)
    return X
Xall = matriz(pd.concat([mc, m[~m.janela_completa]]))
X = Xall.loc[mc.index]; y = mc.sucesso.astype(int)
tr, te = mc.ano.le(2023), mc.ano.ge(2024)
modelo = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=2000, C=0.5))
modelo.fit(X[tr], y[tr]); p_te = modelo.predict_proba(X[te])[:, 1]
res = pd.Series({"Sorteio (modelo burro)": 0.5,
                 "Só: era titular antes?": roc_auc_score(y[te], X.pct_titular_antes[te].fillna(0)),
                 "Só: nota antes": roc_auc_score(y[te], X.nota_antes[te].fillna(X.nota_antes.median())),
                 "Só: idade": roc_auc_score(y[te], X.idade_chegada[te].fillna(27)),
                 "Modelo (regressão logística)": roc_auc_score(y[te], p_te)}).round(3)
print(f"treino: {tr.sum():,} contratações | teste: {te.sum():,}".replace(",", "."))
display(res.rename("AUC no teste (2024-2025)").to_frame())
dec = pd.DataFrame({"decimo": pd.qcut(p_te, 10, labels=range(1, 11)), "y": y[te].values}).groupby("decimo", observed=True).y.mean()
fig, ax = plt.subplots(figsize=(10, 4.5))
ax.bar(dec.index.astype(str), dec.values, color=[CINZA] * 9 + [VERDE])
for i, v_ in enumerate(dec.values):
    ax.text(i, v_ + 0.01, f"{v_:.0%}", ha="center", fontsize=9)
ax.axhline(y[te].mean(), ls="--", c="gray", lw=1); ax.text(-0.4, y[te].mean() + 0.01, f"média do teste {y[te].mean():.0%}", fontsize=8, color="gray")
ax.yaxis.set_major_formatter(PercentFormatter(1)); ax.set_xlabel("Décimo da nota do modelo (1 = menos indicados, 10 = mais indicados)")
ax.set_ylabel("% que virou titular"); ax.set_title("Teste 2024-2025: quanto mais o modelo indica, mais vira titular")
salvar_figura(fig, "mercado_decimos")
plt.show()
"""),
    md("""
**Como ler:** AUC = chance de o modelo dar nota maior a um sucesso do que a um não-sucesso sorteados (0,5 = sorteio, 1 = perfeito).
O modelo junta os sinais e passa de qualquer variável sozinha. No gráfico, os 10% mais indicados viram titular cerca de 5 vezes mais que os 10% menos indicados.
"""),
    py(r"""
coef = pd.Series(modelo[-1].coef_[0], X.columns).sort_values()
coef = coef[coef.abs() >= 0.04]
fig, ax = plt.subplots(figsize=(9, 6))
ax.barh(coef.index, coef.values, color=[VERDE if c > 0 else "#c62828" for c in coef.values])
ax.axvline(0, c="black", lw=0.8); ax.set_xlabel("Peso no modelo (variáveis padronizadas; + ajuda a virar titular)")
ax.set_title("O que o modelo usa (pesos com |valor| ≥ 0,04)")
plt.show()
"""),
    md("""
## 7b. Três sinais a mais: ajudam?

- **Nível da liga de origem:** quanto a nota infla naquela liga em relação à Série A (Passo 09). Vira `nota_ajustada_antes` = nota − inflação.
- **Força do clube de destino:** pontos por jogo na temporada **anterior** (e se estava na A ou na B).
- **Concorrência na posição:** quantos titulares da mesma posição (40%+ dos jogos nos 180 dias antes) o clube já tinha e que seguiam lá,
  comparado com o normal da posição (mediana: goleiro 0, defensor 2, meia 2, atacante 1).

Todos usam só o que se sabia **na chegada**. O modelo acima já inclui a concorrência; abaixo, cada sinal testado separadamente:
"""),
    py(r"""
t = mc.copy(); t["Concorrentes titulares"] = t.concorrentes_titulares.clip(upper=6).map(lambda v: "6+" if v == 6 else (f"{v:.0f}" if pd.notna(v) else None))
g = t.dropna(subset=["Concorrentes titulares"]).groupby(["posicao", "Concorrentes titulares"]).sucesso.agg(["mean", "size"]).reset_index()
g = g[g["size"] >= 20]
fig, ax = plt.subplots(figsize=(11, 4.5))
nomes_pos = {"G": "Goleiro", "D": "Defensor", "M": "Meia", "F": "Atacante"}
for pos, cor in zip(["G", "D", "M", "F"], ["#6d4c41", AZUL, VERDE, "#ef6c00"]):
    q = g[g.posicao.eq(pos)]
    ax.plot(q["Concorrentes titulares"], q["mean"], marker="o", color=cor, label=f"{nomes_pos[pos]}")
ax.yaxis.set_major_formatter(PercentFormatter(1)); ax.set_xlabel("Titulares da mesma posição que o clube já tinha na chegada")
ax.set_ylabel("% que virou titular"); ax.set_title("Concorrência na posição x virar titular (pontos com 20+ contratações)"); ax.legend()
salvar_figura(fig, "mercado_concorrencia")
plt.show()

rng_b = np.random.default_rng(0)
def auc_com(extras):
    Xa = matriz(pd.concat([mc, m[~m.janela_completa]]), extras).loc[mc.index]
    mod = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=3000, C=0.5)).fit(Xa[tr], y[tr])
    return mod.predict_proba(Xa[te])[:, 1]
base_p = auc_com(()); yt = y[te].values
linhas = []
for nome, ex in [("Sem os três (modelo inicial)", ()), ("+ nível da liga de origem", ("nivel",)), ("+ força do clube de destino", ("forca",)),
                 ("+ concorrência na posição", ("conc",)), ("+ os três", ("nivel", "forca", "conc"))]:
    pp = auc_com(ex); dif = []
    for _ in range(500):
        i = rng_b.integers(0, len(yt), len(yt)); dif.append(roc_auc_score(yt[i], pp[i]) - roc_auc_score(yt[i], base_p[i]))
    linhas.append({"Modelo": nome, "AUC no teste": round(roc_auc_score(yt, pp), 3),
                   "Ganho sobre o inicial": round(np.mean(dif), 3), "IC 95% do ganho": f"[{np.percentile(dif, 2.5):.3f}; {np.percentile(dif, 97.5):.3f}]"})
pd.DataFrame(linhas)
"""),
    md("""
**Leitura honesta:**
- A **concorrência** tem efeito claro quando olhada sozinha (meia que chega sem concorrente titular vira titular bem mais do que quem chega com 5),
  mas no modelo o ganho é pequeno e o intervalo encosta no zero. Motivo: clube cheio de titulares na posição contrata quem já era **reserva**
  (correlação de −0,27 com os minutos antes), e o modelo já via isso pelos minutos e pela titularidade anterior. Fica no modelo por ser barata e fazer sentido.
- **Nível da liga** não acrescenta: a liga de origem já entra como categoria, e o fator do Passo 09 mede a nota, não a chance de virar titular.
  (Cuidado registrado: esse fator foi estimado com trocas de 2022 a 2026, que incluem o período de teste.)
- **Força do clube** não pesa: em clube forte ou fraco, cerca de 1 em 3 contratados vira titular.
"""),
    md("""
## 7c. Posição fina pelo grid

A posição da API só diz goleiro, defensor, meia ou atacante. Pelo grid da escalação (linha:coluna) dá para separar 7 funções (mesma regra do Passo 08),
tirada dos jogos **antes** da chegada (80% dos casos; o resto usa a carreira). A concorrência também passa a ser contada **na mesma função**.
"""),
    py(r"""
t = mc.dropna(subset=["funcao"]).groupby("funcao").sucesso.agg(["mean", "size"]).sort_values("mean")
fig, ax = plt.subplots(figsize=(10, 4.5))
ax.barh(t.index, t["mean"], color=AZUL)
for i, (mu, n) in enumerate(zip(t["mean"], t["size"])):
    ax.text(mu + 0.005, i, f"{mu:.0%} (n={n})", va="center", fontsize=9)
ax.axvline(mc.sucesso.mean(), ls="--", c="gray", lw=1); ax.xaxis.set_major_formatter(PercentFormatter(1))
ax.set_xlabel("% que virou titular (12 meses)"); ax.set_title("Por função (grid da escalação, jogos antes da chegada); tracejado = média")
salvar_figura(fig, "mercado_por_funcao")
plt.show()
display(pd.crosstab(mc.posicao, mc.funcao).rename_axis(index="Posição da API", columns="Função pelo grid"))

med_f = mc.groupby("funcao").concorrentes_funcao.median()
def matriz_fina(t, conc):
    X = matriz(t, ("conc",) if conc in ("pos", "ambas") else ())
    X = X.drop(columns=[c for c in X.columns if c.startswith("posicao_")])
    X = pd.concat([X, pd.get_dummies(t[["funcao"]].fillna("?"), dtype=float)], axis=1)
    if conc in ("funcao", "ambas"):
        X["concorrentes_funcao_acima_do_normal"] = t.concorrentes_funcao - t.funcao.map(med_f)
    return X
todos = pd.concat([mc, m[~m.janela_completa]])
def prev_fina(conc):
    Xa = matriz_fina(todos, conc).loc[mc.index]
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=3000, C=0.5)).fit(Xa[tr], y[tr]).predict_proba(Xa[te])[:, 1]
atual = auc_com(("conc",)); linhas = []
for nome, pp in [("Posição da API + concorrência (modelo atual)", atual), ("Função fina + concorrência por posição", prev_fina("pos")),
                 ("Função fina + concorrência na função", prev_fina("funcao")), ("Função fina + as duas concorrências", prev_fina("ambas"))]:
    dif = []
    for _ in range(500):
        i = rng_b.integers(0, len(yt), len(yt)); dif.append(roc_auc_score(yt[i], pp[i]) - roc_auc_score(yt[i], atual[i]))
    linhas.append({"Modelo": nome, "AUC no teste": round(roc_auc_score(yt, pp), 3), "Ganho sobre o atual": round(np.mean(dif), 3),
                   "IC 95% do ganho": f"[{np.percentile(dif, 2.5):.3f}; {np.percentile(dif, 97.5):.3f}]"})
pd.DataFrame(linhas)
"""),
    md("""
**Leitura honesta:**
- A função fina **descreve** bem o mercado: zagueiro, goleiro e lateral contratados viram titular perto de 40% das vezes; ponta e centroavante, só 1 em 4
  (atacante tem mais concorrência e mais troca de técnico por resultado).
- Mas **não melhora a previsão**: o AUC fica em 0,66 em todas as versões. O que a função acrescenta, o modelo já via pela posição da API e pelos minutos antes.
- Conclusão do 7b e do 7c: com dados públicos de **antes** da chegada, o teto fica perto de **0,66**. Para passar disso seria preciso o que a API não tem:
  salário e valor pago, pedido do técnico, lesões e o estilo do jogador comparado ao do time (o caminho dos gêmeos, Passos 08 a 10).
- Fica registrado: o mapa de funções do grid é uma heurística (ex.: Gerson aparece como "ponta" porque jogava aberto num 4-2-3-1).
"""),
    md("""
## 7d. Lesões antes da chegada

A API tem a lista de desfalques por jogo (lesão, doença, suspensão...). Contei só lesão e doença, nos 365 dias antes da chegada, **apenas no período coberto**:
Série A desde **06/2024**; Europa, MLS, Turquia e Rússia desde **meados de 2022** (a Série B não tem). Entram as contratações com 120+ dias cobertos:
quase todas de 2025 vindas da Série A, mais quem veio do exterior desde 2023. A validação no tempo das seções anteriores não serve (o treino quase não tem lesão). Uso validação cruzada (5 partes, repetida 40 vezes) dentro desse grupo.
- `lesao_por_180d`: jogos perdidos por lesão a cada 180 dias cobertos (só com 120+ dias cobertos);
- `chegou_lesionado`: estava fora por lesão entre o último jogo e a chegada.
"""),
    py(r"""
from sklearn.model_selection import RepeatedStratifiedKFold
sl = mc[mc.lesao_por_180d.notna()].copy()
print(f"Contratações com lesões medidas: {len(sl)} | por ano: {sl.ano.value_counts().sort_index().to_dict()} | origem Série A: {sl.liga_origem.eq('Série A').mean():.0%} | sucesso: {sl.sucesso.mean():.0%}")
print(sl.assign(origem=np.where(sl.liga_origem.eq("Série A"), "Série A", "exterior e outras"))
        .groupby(["origem", pd.cut(sl.lesao_jogos_perdidos_antes, [-1, 0, 2, 5, 100], labels=["0", "1-2", "3-5", "6+"])], observed=True)
        .sucesso.agg(["mean", "size"]).round(2).unstack(0).to_string())
sl["Jogos perdidos por lesão (365 dias antes)"] = pd.cut(sl.lesao_jogos_perdidos_antes, [-1, 0, 2, 5, 100], labels=["0", "1-2", "3-5", "6+"])
t = sl.groupby("Jogos perdidos por lesão (365 dias antes)", observed=True).sucesso.agg(["mean", "size"])
fig, ax = plt.subplots(figsize=(9, 4))
ax.bar(t.index.astype(str), t["mean"], color=[AZUL, AZUL, AZUL, "#c62828"])
for i, (mu, n) in enumerate(zip(t["mean"], t["size"])):
    ax.text(i, mu + 0.01, f"{mu:.0%}\n(n={n})", ha="center", fontsize=9)
ax.axhline(sl.sucesso.mean(), ls="--", c="gray", lw=1); ax.yaxis.set_major_formatter(PercentFormatter(1)); ax.set_ylim(0, t["mean"].max() + 0.1)
ax.set_xlabel("Jogos perdidos por lesão ou doença no clube anterior (365 dias antes da chegada)"); ax.set_ylabel("% que virou titular")
ax.set_title("Contratações com lesões medidas (2023-2025): lesão antes da chegada x virar titular (tracejado = média)")
salvar_figura(fig, "mercado_lesoes")
plt.show()
display(sl.groupby("chegou_lesionado").sucesso.agg(["mean", "size"]).rename(index={0.0: "Não", 1.0: "Sim"}).rename_axis("Chegou lesionado?").round(2))

ys = sl.sucesso.astype(int).values
def matriz_les(t, com):
    X = matriz(t).drop(columns=[c for c in matriz(t).columns if c.startswith("liga_origem_")])   # quase todos vêm da Série A
    if com:
        X["lesao_por_180d"] = t.lesao_por_180d; X["chegou_lesionado"] = t.chegou_lesionado
    return X
a0, a1 = [], []
for itr, ite in RepeatedStratifiedKFold(n_splits=5, n_repeats=40, random_state=0).split(sl, ys):
    for com, acc in [(False, a0), (True, a1)]:
        Xs = matriz_les(sl, com).values
        mod_ = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=3000, C=0.5)).fit(Xs[itr], ys[itr])
        acc.append(roc_auc_score(ys[ite], mod_.predict_proba(Xs[ite])[:, 1]))
dif = np.array(a1) - np.array(a0)
pd.DataFrame({"AUC médio (validação cruzada)": [round(np.mean(a0), 3), round(np.mean(a1), 3)],
              "Ganho médio": ["", f"{dif.mean():+.3f}"], "Rodadas em que ganhou": ["", f"{(dif > 0).mean():.0%}"],
              "Faixa do ganho (2,5%–97,5%)": ["", f"[{np.percentile(dif, 2.5):+.3f}; {np.percentile(dif, 97.5):+.3f}]"]},
             index=["Sem lesões", "Com lesões"])
"""),
    md("""
**Leitura honesta (refeita em 19/12 com a coleta completa da API):**
- Com só as 275 contratações de 2025 vindas da Série A, quem perdeu 6+ jogos por lesão virou titular bem menos (18% x 28%) e o AUC subia 0,03.
- Com a coleta completa (432 casos, incluindo quem veio da Europa, MLS etc. desde 2023), o efeito **some**: quem vem do exterior com 6+ jogos perdidos
  vira titular tanto quanto os outros (39%), e o ganho no modelo vai a zero (ganha em metade das rodadas).
- Conclusão: **lesão antes da chegada não é um sinal geral**. O que parecia sinal era amostra pequena (ou algo específico de trocas dentro da Série A, que só dá para checar com mais anos).
- Lição de método registrada: um ganho "promissor" com 275 casos e faixa incluindo o zero não deve ir para o modelo antes de mais dados.
"""),
    md("""
## 7e. Encaixe de estilo com o clube de destino

Ideia dos gêmeos levada ao mercado: o clube contrata alguém que **joga parecido** com quem já ocupa a função? E quem chega com números **melhores** que os titulares?
Feito pelo `scripts/api_encaixe_estilo.py`, só com informação de **antes** da chegada:
- **perfil do contratado:** 16 métricas por 90 (chutes, passes, passes decisivos, desarmes, interceptações, duelos, dribles, faltas, % de passe, % de duelo...) nos 365 dias antes, com 450+ minutos;
- **referência do clube:** os titulares da **mesma função pelo grid** no clube de destino nos 180 dias antes da chegada, com o perfil deles **no clube**;
- `encaixe_estilo` = correlação entre os dois perfis (métricas padronizadas dentro da função): +1 = mesmo estilo;
- `distancia_estilo` = distância média entre os perfis;
- `nota_vs_titulares` = nota do contratado antes (ajustada pela liga) menos a nota dos titulares da função no clube.
Goleiros ficam fora (métricas de linha).
"""),
    py(r"""
enc = pd.read_parquet(D / "tratados" / "contratacoes_encaixe.parquet")
me = mc.merge(enc.drop(columns="funcao"), on=["player_id", "clube_id", "chegada"], how="left")
me.index = mc.index
print(f"Com encaixe de estilo: {me.encaixe_estilo.notna().mean():.0%} | com nota x titulares: {me.nota_vs_titulares.notna().mean():.0%}")
print(f"Faltam: sem 450 minutos antes {me.s_passes_total.isna().mean():.0%} | clube sem titular da função medido {me.referencias_no_clube.fillna(0).eq(0).mean():.0%}")
fig, axs = plt.subplots(1, 3, figsize=(15, 4.2), sharey=True)
for ax, col, tit in zip(axs, ["encaixe_estilo", "distancia_estilo", "nota_vs_titulares"],
                        ["Encaixe de estilo (1 = menos parecido)", "Distância de estilo (1 = mais perto)", "Nota x titulares do clube (1 = pior que eles)"]):
    q = pd.qcut(me[col], 5, labels=["1", "2", "3", "4", "5"])
    t = me.groupby(q, observed=True).sucesso.agg(["mean", "size"])
    ax.bar(t.index.astype(str), t["mean"], color=AZUL)
    for i, (mu, n) in enumerate(zip(t["mean"], t["size"])):
        ax.text(i, mu + 0.01, f"{mu:.0%}", ha="center", fontsize=9)
    ax.axhline(me.loc[me[col].notna(), "sucesso"].mean(), ls="--", c="gray", lw=1)
    ax.set_title(tit, fontsize=10); ax.set_xlabel("quinto (cerca de 300 a 430 contratações cada)")
axs[0].set_ylabel("% que virou titular"); axs[0].yaxis.set_major_formatter(PercentFormatter(1)); axs[0].set_ylim(0, 0.52)
fig.suptitle("Encaixe com o clube de destino x virar titular (tracejado = média do grupo medido)")
salvar_figura(fig, "mercado_encaixe")
plt.show()

def auc_enc(extras):
    Xa = matriz(mc, ("conc",))
    for k in extras:
        Xa[k] = me[k]
    if "nota_vs_titulares" in extras:
        Xa["sem_referencia_no_clube"] = me.nota_vs_titulares.isna().astype(int)
    mod = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=3000, C=0.5)).fit(Xa[tr], y[tr])
    return mod.predict_proba(Xa[te])[:, 1]
atual_e = auc_enc(()); linhas = []
for nome, ex in [("Modelo atual (com concorrência)", ()), ("+ encaixe de estilo", ("encaixe_estilo",)), ("+ distância de estilo", ("distancia_estilo",)),
                 ("+ nota x titulares do clube", ("nota_vs_titulares",)), ("+ os três", ("encaixe_estilo", "distancia_estilo", "nota_vs_titulares"))]:
    pp = auc_enc(ex); dif = []
    for _ in range(500):
        i = rng_b.integers(0, len(yt), len(yt)); dif.append(roc_auc_score(yt[i], pp[i]) - roc_auc_score(yt[i], atual_e[i]))
    linhas.append({"Modelo": nome, "AUC no teste": round(roc_auc_score(yt, pp), 3), "Ganho sobre o atual": round(np.mean(dif), 3),
                   "IC 95% do ganho": f"[{np.percentile(dif, 2.5):.3f}; {np.percentile(dif, 97.5):.3f}]"})
display(pd.DataFrame(linhas))
s_ = me[me.nota_vs_titulares.notna() & me.nota_antes.notna()]
pd.crosstab(pd.qcut(s_.nota_antes, 3, labels=["nota própria baixa", "média", "alta"]),
            pd.qcut(s_.nota_vs_titulares, 3, labels=["pior que os titulares", "parecida", "melhor"]),
            values=s_.sucesso, aggfunc="mean").round(2)
"""),
    md("""
**Leitura honesta:**
- **Jogar parecido com os titulares não ajuda:** o % que vira titular é quase o mesmo no quinto menos parecido (36%) e no mais parecido (37%); no meio oscila sem ordem (de 29% a 42%).
  A distância de estilo parece separar (42% x 33%), mas é porque quem tem perfil "médio" é quem jogou mais minutos antes, e isso o modelo já vê.
- **Chegar melhor que os titulares** tem um degrau claro (24% → 44%), mas quase todo ele vem da **nota própria** do jogador (correlação de 0,71).
  Na tabela cruzada sobra um efeito pequeno só no meio (nota média: 28% pior que os titulares x 41% melhor).
- **No modelo nada disso acrescenta** (ganhos de zero, faixas dos dois lados do zero).
- Conclusão: com métricas de evento por 90, o "encaixe de estilo" não prevê quem vira titular. Isso **não** quer dizer que o estilo não importa para o técnico:
  quer dizer que essas métricas de evento não captam o que faz o técnico escolher (movimentação sem bola, posicionamento, tática, que só se medem com tracking ou vídeo).
  O Passo 10 (gêmeos) continua útil para **procurar** nomes parecidos com uma referência, não para prever se o contratado vai ser titular.
"""),
    md("""
## 8. É sorte? (teste de permutação)

Embaralho os rótulos de sucesso do treino 200 vezes, treino de novo e meço o AUC no teste. Se o modelo real fosse sorte, ele ficaria no meio desses.
"""),
    py(r"""
rng = np.random.default_rng(0)
emb = []
for _ in range(200):
    yy = pd.Series(rng.permutation(y[tr].values), index=y[tr].index)
    emb.append(roc_auc_score(y[te], modelo.fit(X[tr], yy).predict_proba(X[te])[:, 1]))
modelo.fit(X[tr], y[tr])
real = res["Modelo (regressão logística)"]
fig, ax = plt.subplots(figsize=(9, 4))
ax.hist(emb, bins=25, color=CINZA); ax.axvline(real, c=VERDE, lw=2)
ax.text(real, ax.get_ylim()[1] * 0.9, f"  modelo real: {real:.3f}", color=VERDE)
ax.set_xlabel("AUC no teste com rótulos embaralhados"); ax.set_ylabel("vezes"); ax.set_title("200 modelos treinados com rótulos sorteados")
plt.show()
print(f"Embaralhados que chegaram ao AUC real: {np.mean(np.array(emb) >= real):.1%} | maior AUC embaralhado: {max(emb):.3f}")
"""),
    md("""
**Leitura:** nenhum dos 200 modelos com rótulos sorteados chega ao real (o maior fica em torno de 0,64: como vários sinais andam juntos, até pesos ao acaso às vezes apontam na direção certa). Diferente do Passo 05 (25 casos, 64% dos sorteados empatavam com o real),
com 3,7 mil contratações o sinal existe. Ele é **modesto** (AUC perto de 0,66): o modelo ordena bem os extremos, mas não "acerta" contratação por contratação.
"""),
    md("""
## 9. Resultado: as chegadas de 2026 (ainda cedo)

O modelo, treinado com todas as contratações com 12 meses (2018–2025), dá nota às chegadas de 2026. A coluna "% titular até agora" é parcial (menos de 12 meses).
"""),
    py(r"""
modelo.fit(X, y)
novos = m[~m.janela_completa].copy()
novos["Chance de virar titular"] = modelo.predict_proba(Xall.loc[novos.index])[:, 1]
cols = ["jogador", "clube", "clube_anterior", "chegada", "idade_chegada", "posicao", "liga_origem", "pct_titular_antes", "Chance de virar titular", "pct_titular_depois"]
nomes_col = {"jogador": "Jogador", "clube": "Clube", "clube_anterior": "Veio de", "chegada": "Chegada", "idade_chegada": "Idade",
             "posicao": "Pos.", "liga_origem": "Liga de origem", "pct_titular_antes": "% titular antes", "pct_titular_depois": "% titular até agora"}
cz26 = novos[novos.clube.eq("Cruzeiro")].sort_values("Chance de virar titular", ascending=False)[cols].rename(columns=nomes_col)
display(cz26.style.format({"Idade": "{:.0f}", "% titular antes": "{:.0%}", "Chance de virar titular": "{:.0%}", "% titular até agora": "{:.0%}", "Chegada": "{:%d/%m/%Y}"}))
"""),
    py(r"""
fig, ax = plt.subplots(figsize=(11, 6))
t = cz26.dropna(subset=["% titular até agora"])
ax.scatter(t["Chance de virar titular"], t["% titular até agora"], s=60, color=AZUL, zorder=3)
for _, r in t.iterrows():
    ax.annotate(r.Jogador, (r["Chance de virar titular"], r["% titular até agora"]), xytext=(5, 3), textcoords="offset points", fontsize=8)
ax.axhline(0.40, ls="--", c="gray", lw=1); ax.axvline(novos["Chance de virar titular"].median(), ls=":", c="gray", lw=1)
ax.xaxis.set_major_formatter(PercentFormatter(1)); ax.yaxis.set_major_formatter(PercentFormatter(1))
ax.set_xlabel("Chance de virar titular (modelo, só com dados de antes da chegada)"); ax.set_ylabel("% titular até agora (parcial)")
ax.set_title("Cruzeiro 2026: o que o modelo dizia na chegada x o que aconteceu até agora\n(tracejado = corte de 40%; pontilhado = mediana das chegadas de 2026 no mercado)")
salvar_figura(fig, "mercado_cruzeiro_2026")
plt.show()
"""),
    md("""
## 10. Limites

- **"Virou titular" não é "foi bom".** A regra não vê custo, desempenho nem revenda (o veredito do Felipe vê). É a régua objetiva possível para o mercado inteiro.
- **Cobertura:** estaduais não estão na base; Europa só desde 2025 (a coleta segue e o passo pode ser refeito). Quem veio de liga sem estatística entra com `sem_stats_antes`.
- **Mesmo jogo, regra diferente:** um goleiro reserva quase nunca vira titular; a posição entra no modelo para isso.
- **Já testado (7b e 7c):** nível da liga de origem, força do clube, concorrência na posição e função fina pelo grid acrescentam pouco ou nada ao AUC (teto perto de 0,67).
- **Lesões (7d):** com 432 casos não há sinal (o efeito visto só em 2025 sumiu com a coleta completa); rechecar trocas dentro da Série A em 2027.
- **Encaixe de estilo (7e):** parecer com os titulares da função não prevê nada; chegar com nota melhor que eles é quase só a nota própria.
- **O que falta:** valor/salário (não temos) e o que só tracking ou vídeo mostram (sem bola, tática).
"""),
])


# ----------------------------------------------------------------------------------------------- Passo 12
salvar("Passo_12_ferramenta_de_gemeos.ipynb", [
    md("""
# Passo 12 | Ferramenta de gêmeos para o scout

**Para que serve:** escolher um jogador e achar os jogadores com as **características mais parecidas**, para a equipe de scout avaliar se faz sentido.
**Não prevê** se o jogador vai dar certo ou virar titular (o Passo 11 mostrou que estilo parecido não prevê isso). É uma lista para o olho do analista.

**Como usar (no VS Code, com o kernel `machine_learning`, que tem `ipywidgets` e `mplsoccer`):**
1. Rode as células abaixo. No painel, digite parte do nome, do clube ou da liga (sem acento funciona) e escolha o jogador na lista.
2. Ajuste os filtros dos gêmeos: mesma posição ou mesma função, temporadas, minutos, idade, países e as métricas da comparação.
3. **Buscar gêmeos** mostra a lista ordenada por "parecido (%)", com as maiores diferenças de cada um.
4. Escolha um gêmeo e clique em **Gerar radar + curvas**: radar dos percentis (azul = jogador, laranja = gêmeo), a curva de cada métrica
   na Série A com os dois marcados e cartões com minutos, idade, altura e nota.
5. **Salvar lista e figura** grava o CSV (abre no Excel) e o PNG em `relatorios/gemeos/` para mandar à equipe.

**Como o "parecido" é calculado** (`scripts/montar_base_gemeos.py` e `notebooks/src/gemeos.py`):
- 17 métricas por 90 da API-Football por jogador e temporada (450+ minutos; sem copas; sem goleiros);
- o nível da liga é descontado (fatores do Passo 09) nas métricas que passaram na validação; liga sem fator fica com o valor bruto e é marcada;
- cada valor vira **percentil contra a Série A 2018-2026** na mesma função pelo grid (900+ minutos);
- distância = raiz da média dos quadrados das diferenças de percentil nas métricas escolhidas; **parecido = 100 − distância**.
"""),
    py(r"""
import matplotlib.pyplot as plt
from IPython.display import display

from src.gemeos import METRICAS, NOMES, achar, buscar_gemeos, carregar_base, figura_comparacao, painel, salvar

base = carregar_base()
print(f"{len(base):,} jogador-temporadas de {base.player_id.nunique():,} jogadores | {(base.pais.astype(str) + base.liga.astype(str)).nunique()} ligas | "
      f"temporadas {base.temporada.min()}-{base.temporada.max()} | nível da liga ajustado em {base.nivel_ajustado.mean():.0%}".replace(",", "."))
display(base.groupby("posicao").size().rename("jogador-temporadas").to_frame().T)
"""),
    md("""
## Painel

(Se aparecer só um texto em vez dos botões, confira se o kernel escolhido no canto superior direito é o `machine_learning`.)
"""),
    py(r"""
painel(base)
"""),
    md("""
## Exemplo sem botões: gêmeos do Gerson (Cruzeiro 2026)

Para usar sem o painel, troque o nome e a temporada na primeira linha.
"""),
    py(r"""
alvo = achar(base, "Gerson", 2026)
gemeos = buscar_gemeos(base, alvo, METRICAS, comparar="posicao", temporadas=(2025, 2026), min_minutos=900, n=10)
print("Alvo:", base.loc[alvo, "rotulo"])
display(gemeos.style.hide(axis="index").background_gradient(subset=["parecido (%)"], cmap="Blues")
        .format({"idade": "{:.1f}", "parecido (%)": "{:.0f}", "nota (percentil Série A)": "{:.0f}"}))
"""),
    py(r"""
fig = figura_comparacao(base, alvo, gemeos.index[0], METRICAS, gemeos.iloc[0]["parecido (%)"])
plt.show()
"""),
    md("""
## Como ler e limites

- **"Parecido" mede estilo e nível juntos** (a nota entra como métrica). Para olhar só o estilo, tire a **Nota** da lista de métricas no painel.
- **Percentil 100 não é "melhor"**: em *Foi driblado* e *Faltas cometidas*, percentil alto quer dizer que acontece muito. O radar mostra o **jeito** de jogar.
- **Liga sem fator de nível** (coluna "nível da liga ajustado" = não): a comparação usa o valor bruto, então um jogador de liga mais fraca pode parecer melhor do que é.
- **Métricas de evento não mostram** posicionamento, movimentação sem bola e tática: a lista é o ponto de partida do scout, que confirma no vídeo.
- **Fonte:** API-Football (plano pago, uso de estudo). Não publicar a base bruta.
"""),
], kernel="machine_learning")

salvar("Passo_13_relatorio_sem_dados_de_evento.ipynb", [
    md("""
# Passo 13 — Relatório do jogador sem dados de evento

**Pergunta:** sem coordenadas (x, y) de cada ação, o que dá para mostrar de um jogador do Brasileirão ou da base **sem inventar dado**?

O relatório de mapas (projeto StatsBomb, Passo 02) precisa de dado de evento. A API-Football traz outra coisa: **escalação** (a casa de cada titular
na formação), **súmula** (minuto de cada gol, quem deu o passe, substituições, cartões) e **totais por jogo** (minutos, nota). Cruzando só isso:

| Painel | De onde vem | O que NÃO é |
|---|---|---|
| Onde é escalado | grid da escalação (linha:coluna), titular | não é onde ele circula; é a casa no desenho tático |
| Quando participa dos gols | minuto do gol e da assistência na súmula; minutos em campo por faixa | não mede chance criada, só o que virou gol |
| Perdendo, empatando, ganhando | placar refeito gol a gol + entrada e saída de campo | não mede comportamento sem bola |
| Parcerias de gol | gol + assistência da súmula | não é rede de passes (a API não diz quem passou para quem) |
| Jogo a jogo | nota da API e minutos | a nota é da API, não nossa |

**Base (Copinha 2024-2026, sub-20, sub-17):** a API só tem os gols da súmula, sem escalação, minutos nem assistência (quase sempre).
Aí o relatório mostra só **quando** e **com que placar** ele marca, em contagem (sem "por 90", porque os minutos não existem).

Kernel: **machine_learning**.
"""),
    py(r"""
import matplotlib.pyplot as plt
import pandas as pd

import src.relatorio_sem_eventos as rse

i = rse.indice()
print(f"{len(i):,} jogadores na busca".replace(",", "."), "|", i.tipo.value_counts().to_dict())
"""),
    md("""
## Conferência: a súmula refeita bate com a API?

Antes de confiar nos painéis, três checagens:
1. **Placar refeito gol a gol = placar final** (com gol contra creditado ao time que se beneficiou e sem a disputa de pênaltis);
2. **Minutos em campo** calculados pela entrada e saída = minutos que a API informa;
3. **Gols e assistências** contados na súmula = os da estatística do jogador.
"""),
    py(r"""
p, e = rse.partidas(), rse.eventos()
g = e[e.tipo == "Goal"].merge(p[["fixture_id", "mandante_id", "gols_m", "gols_v", "status"]], on="fixture_id")
x = g.assign(casa=g.team_id == g.mandante_id).groupby("fixture_id").agg(c=("casa", "sum"), n=("casa", "size"), gm=("gols_m", "first"),
                                                                       gv=("gols_v", "first"), st=("status", "first"))
ok = (x.c == x.gm) & (x.n - x.c == x.gv)
print(f"1. placar refeito = placar final: {ok.mean():.1%} dos {len(x):,} jogos com gol".replace(",", "."))

d = rse.jogos_do_jogador(10008, [2025, 2026])                    # Kaio Jorge, Cruzeiro
j = d["jogos"]
jp = rse._filtro_jogador("jogadores_partida.parquet", 10008, int)
jp = jp[jp.fixture_id.isin(j.fixture_id)]
print(f"2. minutos: diferença mediana entre o calculado e o da API = {(j.minutos - j.minutos_api).abs().median():.0f} min "
      f"(total {j.minutos.sum():.0f} x {j.minutos_api.sum():.0f})")
print(f"3. gols {j.gols.sum()} x {int(jp.goals_total.fillna(0).sum())} da API | assistências {j.assistencias.sum()} x {int(jp.goals_assists.fillna(0).sum())} da API")
"""),
    md("""
As três batem. A pequena diferença no total de minutos (25 em 87 jogos) vem dos acréscimos, que a API conta de outro jeito; jogo a jogo a mediana é zero.

## O painel
"""),
    py(r"""
rse.painel()
"""),
    md("""
## Exemplo 1: Kaio Jorge (Cruzeiro, 2025-2026)
"""),
    py(r"""
fig, dados = rse.relatorio(10008, temporadas=[2025, 2026])
rse.salvar(fig, "exemplo_kaio_jorge_2025_2026")
plt.show()
"""),
    md("""
**Leitura:** titular em 81 dos 87 jogos como **centroavante de referência** (91% na casa central do ataque, formação 4-2-3-1).
Participa de gols o jogo todo, com o pico no **fim do jogo** (1,11 por 90 do minuto 76 em diante).
Pelo placar, rende mais com o time **perdendo** (1,02 por 90) do que empatando (0,63): é um sinal de que aparece quando o time precisa,
mas os minutos perdendo são poucos (16% do tempo), então a diferença ainda é frágil.
As parcerias mostram com quem o gol sai: **Matheus Pereira** é quem mais dá o passe para ele (7) e, junto com o Kaio Arroyo, quem mais recebe dele (3 cada).

## Exemplo 2: base, só a súmula (atacante do Palmeiras U20)

O maior artilheiro da base na API em 2025-2026 (Copinha, Brasileiro sub-20, Copa do Brasil sub-20, Paulista sub-20).
Garoto da base: aparece sem nome (o mesmo cuidado do projeto da Copinha com menores de idade).
"""),
    py(r"""
fig, dados = rse.relatorio(172327, rotulo="Atacante da base (sub-20)")
rse.salvar(fig, "exemplo_base_sub20")
plt.show()
"""),
    md("""
**Leitura:** 27 gols em 20 jogos com gol, a maioria com o time **já ganhando** (15) e no **segundo tempo** (61-75 é a faixa com mais gols).
Sem minutos em campo, não dá para dizer se ele marca mais quando o time ganha ou se só jogou mais tempo nessa situação: por isso o painel fica em contagem.

## Limites

- **Sem dado de evento não há mapa:** nada de onde passa, chuta ou dribla. O relatório de mapas fica no projeto StatsBomb (Passo 02).
- **"Onde é escalado" é o desenho, não o jogo:** um ponta que flutua por dentro aparece na casa de ponta.
- **Gols e assistências são raros:** em poucos jogos, as faixas de minuto e o placar mudam muito com um gol a mais ou a menos.
- **Base sem escalação:** quem joga e não marca não aparece; a busca da base só lista quem fez gol na súmula.
- **A nota é da API-Football:** fórmula fechada, usada só como referência de forma.
- **Fonte:** API-Football (plano pago, uso de estudo). Não publicar a base bruta.
"""),
], kernel="machine_learning")

salvar("Passo_14_comparar_dois_jogadores.ipynb", [
    md("""
# Passo 14 — Comparar dois jogadores pelo nome

Cada jogador aparece **uma vez só**, com **todas as temporadas de liga que temos dele somadas** (2018 a 2026). O filtro de temporada é opcional.

**Como usar** (VS Code, kernel `machine_learning`):
1. Rode as duas células abaixo. O painel abre com **Kaio Jorge x Gabriel Barbosa**, carreira toda.
2. Para trocar, digite parte do nome ou do clube em **Jogador A** e **Jogador B** (sem acento funciona) e clique no jogador na lista.
3. **Para filtrar**, clique numa temporada em **Temporadas** (Ctrl + clique marca mais de uma). Cada jogador tem o seu filtro: dá para comparar o Gabriel de 2019 com o Kaio de 2026, ou o jogador com ele mesmo.
4. Aperte **Comparar**.

Entram jogadores de linha com 450+ minutos somados. Goleiros e copas ficam de fora.
"""),
    py("""
import matplotlib.pyplot as plt
from IPython.display import display

from src import comparar

temps = comparar.carregar_temporadas()
lista = comparar.jogadores(temps)
print(f"{len(lista):,} jogadores, {len(temps):,} temporadas somadas, de {temps.temporada.min()} a {temps.temporada.max()}".replace(",", "."))
"""),
    py("""
comparar.painel(temps, "Kaio Jorge", "Gabriel Barbosa Flamengo")
"""),
    md("""
(Se aparecer só um texto no lugar dos botões, confira se o kernel no canto superior direito é o `machine_learning` e rode a célula de novo.)

## Sem botões: troque os nomes e, se quiser, as temporadas

`None` = todas as temporadas. Para filtrar: `[2026]` ou `[2025, 2026]`.
"""),
    py("""
JOGADOR_A, TEMPORADAS_A = "Kaio Jorge", None
JOGADOR_B, TEMPORADAS_B = "Gabriel Barbosa Flamengo", None

a, b = comparar.escolher(lista, JOGADOR_A), comparar.escolher(lista, JOGADOR_B)
base, ia, ib = comparar.preparar(temps, a, b, TEMPORADAS_A, TEMPORADAS_B)
fig = comparar.figura(base, ia, ib)
plt.show()
fig = comparar.figura_area(base, ia, ib)
plt.show()
display(comparar.tabela(base, ia, ib).style.hide(axis="index"))
"""),
    md("""
## O que entrou na soma, ano a ano
"""),
    py("""
for j in (a, b):
    print(lista.rotulo[j])
    display(comparar.ano_a_ano(temps, j).style.hide(axis="index").format(precision=2))
"""),
    md("""
## Como ler

- **Gráfico:** cada linha é uma métrica e cada ponto é um jogador. **Mais à direita é sempre melhor**, inclusive em "foi driblado" e "faltas cometidas", que têm a escala virada.
- **Gráfico de área:** as mesmas métricas e a mesma escala, agora em roda. **Mais para fora é sempre melhor.** Compare ponta por ponta; o tamanho da área muda com a ordem das métricas e não é uma nota.
- **"Melhor que 81% dos laterais":** ele supera 81% das campanhas de jogadores da mesma função na Série A de 2018 a 2026 (cada temporada com 900+ minutos é uma campanha). Empate não conta como superar.
- **A soma é ponderada:** uma temporada de 2.500 minutos pesa mais que uma de 300.
- **Função:** é a da carreira (onde jogou mais minutos). O filtro de temporada não muda o grupo de comparação.
- **Nível da liga:** a tabela mostra o número que o jogador fez. A porcentagem já desconta o nível da liga, temporada por temporada.
- **"Parecidos":** diferença menor que 10 pontos.

**Limites**
- Carreira longa e carreira curta não são a mesma coisa: a soma inclui o começo e os anos ruins. Para o momento atual, filtre a temporada.
- **A API não mediu tudo:** na Série A, passes certos só existem a partir de setembro de 2020, e faltam os duelos de agosto a dezembro de 2019. Esses jogos ficam "sem dado" (não viram zero), e o rodapé do gráfico avisa.
- Finalizações de 2018 até agosto de 2020 vêm cerca de 35% mais altas para todos os jogadores: a API parece ter mudado a contagem. Isso favorece um pouco quem jogou naqueles anos.
- São números com a bola e duelos; não mostram posicionamento, velocidade nem tática. A nota é uma fórmula fechada da API-Football.

Fonte: API-Football (plano pago, uso de estudo). Não publicar a base bruta.
"""),
], kernel="machine_learning")
