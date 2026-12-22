"""Cria o projeto do Power BI (PBIP) do scouting do Cruzeiro: modelo (TMDL) + páginas (PBIR), lendo powerbi/dados/*.csv.

Saída: powerbi/Cruzeiro_Scouting.pbip (fora do GitHub: os dados são da API-Football). Para o GitHub vão só os prints.
ATENÇÃO: rodar de novo RECRIA o relatório e apaga mudanças feitas à mão no Power BI.
Para só atualizar os números: rode scripts/powerbi_dados.py e clique em "Atualizar" no Power BI.
Uso:  python -X utf8 scripts\\powerbi_gerar.py
"""
import hashlib
import json
import shutil
import uuid
import zipfile
from pathlib import Path

import pandas as pd

PASTA = Path(__file__).resolve().parents[1]
RAIZ = PASTA / "powerbi"
DADOS = RAIZ / "dados"
NOME = "Cruzeiro_Scouting"
REL, MOD = RAIZ / f"{NOME}.Report", RAIZ / f"{NOME}.SemanticModel"
TEMA_PBIX = Path(r"E:\resultado_2026\powerbi\passo35\Passo35_Encerramento.pbix")      # só para copiar o tema padrão
ESC = 1.5
ATIVA = 0
VC = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.14.0/schema.json"
guid = lambda s: str(uuid.uuid5(uuid.NAMESPACE_URL, "cruzeiro-scouting/" + s))
h20 = lambda s: hashlib.md5(s.encode()).hexdigest()[:20]

AZUL, LARANJA = "#1F5FBF", "#E8710A"
VERMELHO, CINZA, VERDE = "#D93025", "#9AA0A6", "#188038"
PADRAO = "Kaio Jorge (Cruzeiro)"
_ab = pd.read_csv(DADOS / "comparar_a.csv", sep=";", encoding="utf-8-sig").drop_duplicates("id_a").set_index("id_a")["Jogador A"]
ROTULO_A, ROTULO_B = _ab[10008], _ab[10174]              # página 3 abre com Kaio Jorge x Gabriel Barbosa

# ------------------------------------------------------------------ modelo (TMDL)
INTEIRAS = {"idx_alvo", "idx_gemeo", "id_a", "id_b", "Temporada A", "Temporada B", "player_id", "Ranking", "Temporada", "OrdemMétrica", "OrdemFaixa", "OrdemPlacar", "Gols", "Assistências", "Minutos em campo"}
DECIMAIS = {"Idade", "Minutos", "Nota", "Parecido %", "Nota (percentil Série A)", "Escolhido", "Gêmeo@comparacao"}
DATAS = {"Data"}
FORMATOS = {"Idade": "0.0", "Minutos": "#,0", "Parecido %": "0", "Nota (percentil Série A)": "0", "Nota": "0.00", "Escolhido": "0", "Gêmeo@comparacao": "0"}
ORDENAR = {("comparacao", "Métrica"): "OrdemMétrica", ("faixas", "Faixa"): "OrdemFaixa", ("placar", "Placar"): "OrdemPlacar"}
OCULTAS = {"idx_alvo", "idx_gemeo", "id_a", "id_b", "player_id", "OrdemMétrica", "OrdemFaixa", "OrdemPlacar", "Par"}
MEDIDAS = {
    "comparar_a": [("Escolhido A", "SELECTEDVALUE(comparar_a[id_a])", "0"), ("Escolhido B", "SELECTEDVALUE(comparar_b[id_b])", "0"),
                   ("Filtro A", 'IF(ISFILTERED(comparar_a[Temporada A]), CONCATENATEX(VALUES(comparar_a[Temporada A]), comparar_a[Temporada A], ","), "todas")', None),
                   ("Filtro B", 'IF(ISFILTERED(comparar_b[Temporada B]), CONCATENATEX(VALUES(comparar_b[Temporada B]), comparar_b[Temporada B], ","), "todas")', None)],
    "jogadores": [
        ("Time do escolhido", "SELECTEDVALUE ( jogadores[Time], \"escolha um jogador\" )", None),
        ("Posição do escolhido", "SELECTEDVALUE ( jogadores[Posição], \"-\" )", None),
        ("Idade do escolhido", "SELECTEDVALUE ( jogadores[Idade] )", "0.0"),
        ("Minutos em 2026", "SELECTEDVALUE ( jogadores[Minutos] )", "#,0"),
        ("Nota percentil", "SELECTEDVALUE ( jogadores[Nota (percentil Série A)] )", "0"),
    ],
    "gemeos": [("Gêmeos na lista", "COUNTROWS ( gemeos ) + 0", "0")],
    "comparacao": [
        ("Jogador escolhido", "AVERAGE ( comparacao[Escolhido] )", "0"),
        ("Gêmeo (percentil)", "AVERAGE ( comparacao[Gêmeo] )", "0"),
    ],
    "jogos": [
        ("Jogos", "COUNTROWS ( jogos ) + 0", "0"),
        ("Minutos jogados", "SUM ( jogos[Minutos] )", "#,0"),
        ("Gols no período", "SUM ( jogos[Gols] ) + 0", "0"),
        ("Assistências no período", "SUM ( jogos[Assistências] ) + 0", "0"),
        ("Nota média", "AVERAGE ( jogos[Nota] )", "0.00"),
        ("Participações por 90", "DIVIDE ( ( SUM ( jogos[Gols] ) + SUM ( jogos[Assistências] ) ) * 90, SUM ( jogos[Minutos] ) )", "0.00"),
    ],
    "faixas": [
        ("Gols por 90 (faixa)", "DIVIDE ( SUM ( faixas[Gols] ) * 90, SUM ( faixas[Minutos em campo] ) )", "0.00"),
        ("Assistências por 90 (faixa)", "DIVIDE ( SUM ( faixas[Assistências] ) * 90, SUM ( faixas[Minutos em campo] ) )", "0.00"),
    ],
    "placar": [
        ("Gols + assistências por 90 (placar)", "DIVIDE ( ( SUM ( placar[Gols] ) + SUM ( placar[Assistências] ) ) * 90, SUM ( placar[Minutos em campo] ) )", "0.00"),
        ("% do tempo em campo", "DIVIDE ( SUM ( placar[Minutos em campo] ), CALCULATE ( SUM ( placar[Minutos em campo] ), REMOVEFILTERS ( placar[Placar] ) ) )", "0%"),
    ],
    "parcerias": [("Gols da parceria", "SUM ( parcerias[Gols] )", "0")],
}
TABELAS = ["jogadores", "gemeos", "comparacao", "jogos", "faixas", "placar", "parcerias", "comparar_a", "comparar_b"]
RELACOES = [("gemeos", "player_id", "jogadores", "player_id"), ("comparacao", "Par", "gemeos", "Par"),
            ("jogos", "player_id", "jogadores", "player_id"), ("faixas", "player_id", "jogadores", "player_id"),
            ("placar", "player_id", "jogadores", "player_id"), ("parcerias", "player_id", "jogadores", "player_id")]


def q(n):
    return "'" + n.replace("'", "''") + "'"


def tipo(t, c):
    if c in INTEIRAS:
        return "int64", "Int64.Type"
    if c in DECIMAIS or f"{c}@{t}" in DECIMAIS:
        return "double", "type number"
    if c in DATAS:
        return "dateTime", "type date"
    return "string", "type text"


def tabela_tmdl(t):
    cab = list(pd.read_csv(DADOS / f"{t}.csv", sep=";", encoding="utf-8-sig", nrows=0).columns)
    L = [f"table {t}", f"\tlineageTag: {guid(t)}", ""]
    for nome, dax, fmt in MEDIDAS.get(t, []):
        L += [f"\tmeasure {q(nome)} = {dax}"] + ([f"\t\tformatString: {fmt}"] if fmt else []) + [f"\t\tlineageTag: {guid(t + nome)}", ""]
    tipos_m = []
    for c in cab:
        dt, mt = tipo(t, c)
        tipos_m.append(f'{{"{c}", {mt}}}')
        L += [f"\tcolumn {q(c)}", f"\t\tdataType: {dt}"]
        if dt == "dateTime":
            L.append("\t\tformatString: dd/MM/yyyy")
        elif dt == "double":
            L.append(f"\t\tformatString: {FORMATOS.get(f'{c}@{t}', FORMATOS.get(c, '0.00'))}")
        if c in OCULTAS:
            L.append("\t\tisHidden")
        L += [f"\t\tlineageTag: {guid(t + '.' + c)}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {c}"]
        if (t, c) in ORDENAR:
            L.append(f"\t\tsortByColumn: {q(ORDENAR[(t, c)])}")
        L.append("")
    m = ["let",
         f'    Fonte = Csv.Document(File.Contents(Pasta & "{t}.csv"), [Delimiter = ";", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
         "    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),",
         "    Vazios = Table.ReplaceValue(Cabecalho, \"\", null, Replacer.ReplaceValue, Table.ColumnNames(Cabecalho)),",
         f'    Tipos = Table.TransformColumnTypes(Vazios, {{{", ".join(tipos_m)}}}, "pt-BR")',
         "in", "    Tipos"]
    L += [f"\tpartition {t} = m", "\t\tmode: import", "\t\tsource ="] + ["\t\t\t\t" + x for x in m] + [""]
    return "\n".join(L)


def escrever(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def plataforma(pasta, tipo_):
    escrever(pasta / ".platform", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
                                   "metadata": {"type": tipo_, "displayName": NOME}, "config": {"version": "2.0", "logicalId": guid(tipo_)}})


def modelo():
    d = MOD / "definition"
    (d / "tables").mkdir(parents=True)
    (d / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1567\n", encoding="utf-8")
    ref = "\n".join(f"ref table {t}" for t in TABELAS)
    (d / "model.tmdl").write_text("model Model\n\tculture: pt-BR\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: pt-BR\n\n"
                                  "\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n" + ref + "\n", encoding="utf-8")
    (d / "expressions.tmdl").write_text(f'expression Pasta = "{DADOS}\\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n'
                                        f"\tlineageTag: {guid('expr')}\n", encoding="utf-8")
    rel = "".join(f"relationship {guid('rel-' + a + b)}\n\tfromColumn: {a}.{q(ac)}\n\ttoColumn: {b}.{q(bc)}\n\n" for a, ac, b, bc in RELACOES)
    (d / "relationships.tmdl").write_text(rel, encoding="utf-8")
    for t in TABELAS:
        (d / "tables" / f"{t}.tmdl").write_text(tabela_tmdl(t), encoding="utf-8")
    escrever(MOD / "definition.pbism", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
                                        "version": "4.2", "settings": {}})
    plataforma(MOD, "SemanticModel")


# ------------------------------------------------------------------ visuais (PBIR)
def col(t, c):
    return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}


def med(t, m):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": t}}, "Property": m}}


def proj(f, nome=None, ativo=False):
    k = "Column" if "Column" in f else "Measure"
    e, p = f[k]["Expression"]["SourceRef"]["Entity"], f[k]["Property"]
    d = {"field": f, "queryRef": f"{e}.{p}", "nativeQueryRef": nome or p}
    if ativo:
        d["active"] = True
    if nome:
        d["displayName"] = nome
    return d


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def s(v):
    return lit("'" + v.replace("'", "''") + "'")


def titulo(v, texto_, sub=None):
    o = v.setdefault("visualContainerObjects", {})
    o["title"] = [{"properties": {"show": lit("true"), "text": s(texto_), "fontSize": lit("15D"), "bold": lit("true")}}]
    if sub:
        o["subTitle"] = [{"properties": {"show": lit("true"), "text": s(sub), "fontSize": lit("11D")}}]
    return v


def visual(tipo_, query=None, objects=None):
    v = {"visualType": tipo_, "drillFilterOtherVisuals": True}
    if query:
        v["query"] = query
    if objects:
        v["objects"] = objects
    return v


def cartao(ent, medida, rotulo, tam=26):
    p = proj(med(ent, medida), rotulo)
    o = {"value": [{"properties": {"fontSize": lit(f"{tam}D"), "horizontalAlignment": s("center"), "labelDisplayUnits": lit("1D")}, "selector": {"id": "default"}}],
         "label": [{"properties": {"fontSize": lit("12D"), "show": lit("true")}, "selector": {"id": "default"}}],
         "outline": [{"properties": {"show": lit("false")}, "selector": {"id": "default"}}]}
    return visual("cardVisual", {"queryState": {"Data": {"projections": [p]}}}, o)


def condicao(ent, c, valores):
    return {"Version": 2, "From": [{"Name": "d", "Entity": ent, "Type": 0}],
            "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": c}}],
                                            "Values": [[{"Literal": {"Value": "'" + v.replace("'", "''") + "'"}}] for v in valores]}}}]}


def segmentacao(ent, c, nome=None, unico=False, padrao=None, varios=False, busca=False):
    o = {"data": [{"properties": {"mode": s("Dropdown")}}], "header": [{"properties": {"textSize": lit("12D")}}],
         "items": [{"properties": {"textSize": lit("12D")}}]}
    if unico:
        o["selection"] = [{"properties": {"strictSingleSelect": lit("true")}}]
    if varios:                                                # marca várias com um clique, sem precisar do Ctrl
        o["selection"] = [{"properties": {"singleSelect": lit("false"), "selectAllCheckboxEnabled": lit("true")}}]
    if padrao:
        o["general"] = [{"properties": {"filter": {"filter": condicao(ent, c, [padrao])}}}]
    if busca:                                                 # caixa de pesquisa dentro da lista
        o.setdefault("general", [{"properties": {}}])[0]["properties"]["selfFilterEnabled"] = lit("true")
    v = visual("slicer", {"queryState": {"Values": {"projections": [proj(col(ent, c), nome, True)]}}}, o)
    if nome:
        v.setdefault("visualContainerObjects", {})["title"] = [{"properties": {"show": lit("false")}}]
        o["header"][0]["properties"]["text"] = s(nome)
    return v


def texto(linhas, tam=20, negrito=True, cor=None):
    paras = []
    for ln in linhas:
        estilo = {"fontSize": f"{tam}pt"}
        if negrito:
            estilo["fontWeight"] = "bold"
        if cor:
            estilo["color"] = cor
        paras.append({"textRuns": [{"value": ln, "textStyle": estilo}]})
    return visual("textbox", None, {"general": [{"properties": {"paragraphs": paras}}]})


def grafico(tipo_, cat, ys, serie=None, ordenar=None, desc=True, rotulos=True, nomes=None):
    qs = {"Category": {"projections": [proj(cat, None, True)]}, "Y": {"projections": [proj(y, (nomes or {}).get(k)) for k, y in enumerate(ys)]}}
    if serie:
        qs["Series"] = {"projections": [proj(serie)]}
    query = {"queryState": qs}
    if ordenar:
        query["sortDefinition"] = {"sort": [{"field": ordenar, "direction": "Descending" if desc else "Ascending"}], "isDefaultSort": False}
    o = {g: [{"properties": {"fontSize": lit("11D")}}] for g in ("categoryAxis", "valueAxis")}
    o["legend"] = [{"properties": {"show": lit("true"), "position": s("Top"), "fontSize": lit("11D"), "showTitle": lit("false")}}]
    if rotulos:
        o["labels"] = [{"properties": {"show": lit("true"), "fontSize": lit("10D")}}]
    return visual(tipo_, query, o)


def cores(v, pares):
    """pares: (queryRef da medida, cor) — cor fixa por medida."""
    v.setdefault("objects", {})["dataPoint"] = [{"properties": {"fill": {"solid": {"color": lit("'" + c + "'")}}}, "selector": {"metadata": q_}}
                                                for q_, c in pares]
    return v


def cores_categoria(v, ent, c, pares):
    """pares: (valor da categoria, cor) — uma cor por barra."""
    lista = v.setdefault("objects", {}).setdefault("dataPoint", [])
    for valor, cor in pares:
        lista.append({"properties": {"fill": {"solid": {"color": lit("'" + cor + "'")}}},
                      "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": col(ent, c),
                                                                        "Right": {"Literal": {"Value": "'" + valor + "'"}}}}}]}})
    return v


def tabela(ent, colunas, ordenar=None, crescente=True, fonte=11):
    projs, larg = [], []
    for item in colunas:
        c, rot, w = item[:3]
        f = med(ent, c) if len(item) > 3 else col(ent, c)
        projs.append(proj(f, rot))
        larg.append({"properties": {"value": lit(f"{w}D")}, "selector": {"metadata": f"{ent}.{c}"}})
    query = {"queryState": {"Values": {"projections": projs}}}
    if ordenar:
        query["sortDefinition"] = {"sort": [{"field": col(ent, ordenar), "direction": "Ascending" if crescente else "Descending"}], "isDefaultSort": False}
    o = {"values": [{"properties": {"fontSize": lit(f"{fonte}D"), "wordWrap": lit("true")}}],
         "columnHeaders": [{"properties": {"fontSize": lit(f"{fonte}D"), "wordWrap": lit("true")}}],
         "total": [{"properties": {"totals": lit("false")}}], "columnWidth": larg}
    return visual("tableEx", query, o)


PY_ML = r"E:\Anaconda\envs\machine_learning\python.exe"     # o Python do Power BI não tem o mplsoccer: a figura é feita neste ambiente
PY_BASE = f"""import subprocess, tempfile, os
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
saida = os.path.join(tempfile.gettempdir(), "cruzeiro_scouting_radar.png")
r = subprocess.run([r"{PY_ML}", "-X", "utf8", r"{PASTA / 'scripts' / 'powerbi_figura.py'}", str(A), str(B), PAR, saida], capture_output=True, text=True)
if r.returncode == 0:
    img = mpimg.imread(saida)
    fig = plt.figure(figsize=(img.shape[1] / 100, img.shape[0] / 100))
    ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(img); ax.axis("off")
else:
    fig = plt.figure(figsize=(16, 9))
    fig.text(0.02, 0.5, "Erro ao desenhar:\\n" + r.stderr[-1500:], fontsize=9, family="monospace", va="center")
plt.show()
"""
PY_GEMEO = """d = dataset.sort_values("Ranking").iloc[0]
A, B, PAR = int(d["idx_alvo"]), int(d["idx_gemeo"]), str(float(d["Parecido %"]))
""" + PY_BASE
PY_COMPARAR = """d = dataset.iloc[0]
num = lambda v: int(v) if v == v and v is not None else -1
A, B = num(d["Escolhido A"]), num(d["Escolhido B"])
ANOS_A, ANOS_B = str(d["Filtro A"]), str(d["Filtro B"])
""" + PY_BASE.replace("str(A), str(B), PAR, saida", '"jogadores", str(A), ANOS_A, str(B), ANOS_B, saida')


def python_visual(campos, script):
    """Visual de Python (pythonVisual): roda o mesmo código do notebook (radar + curvas)."""
    o = {"script": [{"properties": {"source": s(script), "provider": s("Python")}}]}
    v = visual("pythonVisual", {"queryState": {"Values": {"projections": [proj(c) for c in campos]}}}, o)
    v["visualContainerObjects"] = {"title": [{"properties": {"show": lit("false")}}]}
    return v


# ------------------------------------------------------------------ páginas (coordenadas 1280 x 720)
paginas = []


ALTURAS = {}   # páginas mais altas que 720 (figura do radar)


def pagina(chave, nome, itens, alto=720):
    ALTURAS[chave] = alto
    paginas.append((chave, nome, itens))


def cartoes(lista, y, h, x0=20, larg=1240):
    w = larg / len(lista)
    return [((x0 + k * w, y, w - 8, h), cartao(*c)) for k, c in enumerate(lista)]


# 1. Gêmeos
i = [((20, 6, 560, 40), texto(["Gêmeos: quem joga parecido"], 20)),
     ((20, 42, 560, 22), texto(["Série A e B 2026 (900+ min). Gêmeos: mesma posição, 2025-2026, 900+ min, 17 métricas em percentil"], 10, False, "#5F6368")),
     ((600, 4, 330, 60), segmentacao("jogadores", "Jogador", "Jogador escolhido", True, PADRAO)),
     ((940, 4, 160, 60), segmentacao("gemeos", "País", "País do gêmeo")),
     ((1110, 4, 150, 60), segmentacao("gemeos", "Nível da liga ajustado", "Nível ajustado"))]
i += cartoes([("jogadores", "Time do escolhido", "Time", 20), ("jogadores", "Posição do escolhido", "Posição", 20),
              ("jogadores", "Idade do escolhido", "Idade", 22), ("jogadores", "Minutos em 2026", "Minutos em 2026", 22),
              ("jogadores", "Nota percentil", "Nota (percentil na Série A)", 22), ("gemeos", "Gêmeos na lista", "Gêmeos na lista", 22)], 70, 78)
t = tabela("gemeos", [("Ranking", "#", 34), ("Gêmeo", "Gêmeo", 150), ("Time", "Time", 130), ("Liga", "Liga", 120), ("País", "País", 80),
                      ("Idade", "Idade", 48), ("Minutos", "Min.", 52), ("Parecido %", "Parecido %", 70), ("Maiores diferenças", "Maiores diferenças (gêmeo x escolhido)", 220)],
           "Ranking", True, 10)
i.append(((20, 156, 780, 528), titulo(t, "Os mais parecidos", "Clique num gêmeo para ver a comparação ao lado. Parecido % = 100 menos a distância média entre os percentis")))
g = grafico("clusteredBarChart", col("comparacao", "Métrica"), [med("comparacao", "Jogador escolhido"), med("comparacao", "Gêmeo (percentil)")],
            None, col("comparacao", "Métrica"), False, True, {1: "Gêmeo (ou média da lista)"})
cores(g, [("comparacao.Jogador escolhido", AZUL), ("comparacao.Gêmeo (percentil)", LARANJA)])
i.append(((810, 156, 450, 528), titulo(g, "Métrica a métrica (percentil 0-100)", "Azul = escolhido; laranja = gêmeo clicado (sem clique: média da lista)")))
i.append(((20, 690, 1240, 26), texto(["Não prevê quem vai dar certo: só ordena perfis parecidos para o scout avaliar. Percentil comparado aos jogadores da mesma função na Série A. Dados: API-Football."], 9, False, "#5F6368")))
pagina("gemeos", "1. Gêmeos", i)

# 2. Gêmeo lado a lado (radar + curvas do Passo 12)
i = [((20, 6, 500, 40), texto(["Gêmeo lado a lado"], 20)),
     ((20, 42, 500, 22), texto(["Radar de percentis e a curva de cada métrica na Série A: azul = escolhido, laranja = gêmeo"], 10, False, "#5F6368")),
     ((540, 4, 340, 60), segmentacao("jogadores", "Jogador", "Jogador escolhido", True, PADRAO)),
     ((890, 4, 370, 60), segmentacao("gemeos", "Gêmeo (lista)", "Gêmeo (o 1º da lista, se nenhum)", True))]
i.append(((20, 70, 1240, 900), python_visual([col("gemeos", "idx_alvo"), col("gemeos", "idx_gemeo"), col("gemeos", "Ranking"), col("gemeos", "Parecido %")], PY_GEMEO)))
pagina("lado_a_lado", "2. Gêmeo lado a lado", i, 980)

# 3. Comparar dois jogadores quaisquer (cada um uma vez, com todas as temporadas; filtro de temporada opcional)
i = [((20, 6, 350, 40), texto(["Comparar dois jogadores"], 20)),
     ((20, 42, 350, 22), texto(["Sem filtro de temporada = tudo o que temos, de 2018 a 2026. Sem copas."], 9, False, "#5F6368")),
     ((375, 4, 300, 60), segmentacao("comparar_a", "Jogador A", "Jogador A (azul)", True, ROTULO_A, busca=True)),
     ((680, 4, 130, 60), segmentacao("comparar_a", "Temporada A", "Temporada A", varios=True)),
     ((825, 4, 300, 60), segmentacao("comparar_b", "Jogador B", "Jogador B (laranja)", True, ROTULO_B, busca=True)),
     ((1130, 4, 130, 60), segmentacao("comparar_b", "Temporada B", "Temporada B", varios=True))]
i.append(((20, 70, 1240, 900), python_visual([med("comparar_a", x) for x in ("Escolhido A", "Escolhido B", "Filtro A", "Filtro B")], PY_COMPARAR)))
pagina("comparar", "3. Comparar dois jogadores", i, 980)

# 2. Relatório do jogador
i = [((20, 6, 560, 40), texto(["Relatório do jogador (sem dados de evento)"], 20)),
     ((20, 42, 560, 22), texto(["2025-2026, todas as competições da API: escalação e súmula, sem mapa de passes ou chutes"], 10, False, "#5F6368")),
     ((600, 4, 330, 60), segmentacao("jogadores", "Jogador", "Jogador escolhido", True, PADRAO))]
i += cartoes([("jogos", "Jogos", "Jogos", 24), ("jogos", "Minutos jogados", "Minutos", 24), ("jogos", "Gols no período", "Gols", 24),
              ("jogos", "Assistências no período", "Assistências", 24), ("jogos", "Participações por 90", "Gols + assist. por 90", 24),
              ("jogos", "Nota média", "Nota média (API)", 24)], 70, 78)
g = grafico("columnChart", col("faixas", "Faixa"), [med("faixas", "Gols por 90 (faixa)"), med("faixas", "Assistências por 90 (faixa)")],
            None, col("faixas", "Faixa"), False, False, {0: "Gols por 90", 1: "Assistências por 90"})
cores(g, [("faixas.Gols por 90 (faixa)", AZUL), ("faixas.Assistências por 90 (faixa)", LARANJA)])
i.append(((20, 156, 410, 300), titulo(g, "Quando participa dos gols", "Por 90 minutos em campo em cada faixa do jogo")))
g = grafico("clusteredColumnChart", col("placar", "Placar"), [med("placar", "Gols + assistências por 90 (placar)")], None, col("placar", "Placar"), False, True,
            {0: "Gols + assistências por 90"})
cores_categoria(g, "placar", "Placar", [("perdendo", VERMELHO), ("empatando", CINZA), ("ganhando", VERDE)])
g["objects"]["legend"] = [{"properties": {"show": lit("false")}}]
i.append(((440, 156, 400, 300), titulo(g, "Placar no momento do lance", "Gols + assistências por 90 com o time perdendo, empatando ou ganhando")))
g = grafico("clusteredBarChart", col("parcerias", "Parceiro"), [med("parcerias", "Gols da parceria")], col("parcerias", "Sentido"),
            med("parcerias", "Gols da parceria"), True, True)
i.append(((850, 156, 410, 300), titulo(g, "Parcerias de gol", "Gols em dupla em 2025-2026: quem passou para ele e para quem ele passou (cores na legenda)")))
g = grafico("lineChart", col("jogos", "Data"), [med("jogos", "Nota média")], None, col("jogos", "Data"), False, False, {0: "Nota da API"})
cores(g, [("jogos.Nota média", AZUL)])
g["objects"]["lineStyles"] = [{"properties": {"showMarker": lit("true"), "strokeWidth": lit("2L")}}]
g["objects"]["legend"] = [{"properties": {"show": lit("false")}}]
i.append(((20, 464, 1240, 222), titulo(g, "Forma jogo a jogo", "Nota da API-Football em cada partida (fórmula fechada: só referência)")))
i.append(((20, 690, 1240, 26), texto(["Faixas e placar são por 90 minutos em campo naquela situação: poucos minutos deixam o número instável. Dados: API-Football."], 9, False, "#5F6368")))
pagina("jogador", "4. Relatório do jogador", i)


def escrever_pagina(d, chave, nome, itens):
    pid = h20("pagina-" + chave)
    escrever(d / "pages" / pid / "page.json", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
                                               "name": pid, "displayName": nome, "displayOption": "FitToPage" if ALTURAS.get(chave, 720) == 720 else "FitToWidth",
                                               "height": round(ALTURAS.get(chave, 720) * ESC), "width": 1920})
    for k, item in enumerate(itens):
        (x, y, w, h), v = item[0], item[1]
        vid = h20(f"{pid}-{k}")
        z = k * 1000
        obj = {"$schema": VC, "name": vid, "position": {"x": round(x * ESC, 1), "y": round(y * ESC, 1), "z": z, "height": round(h * ESC, 1),
                                                      "width": round(w * ESC, 1), "tabOrder": z}, "visual": v}
        escrever(d / "pages" / pid / "visuals" / vid / "visual.json", obj)
    return pid


def relatorio():
    d = REL / "definition"
    ids = [escrever_pagina(d, *p) for p in paginas]
    escrever(d / "pages" / "pages.json", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
                                           "pageOrder": ids, "activePageName": ids[ATIVA]})
    escrever(d / "version.json", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    with zipfile.ZipFile(TEMA_PBIX) as z:
        base = json.loads(z.read("Report/definition/report.json").decode("utf-8-sig"))
        tema = base["themeCollection"]["baseTheme"]["name"]
        destino = REL / "StaticResources" / "SharedResources" / "BaseThemes" / f"{tema}.json"
        destino.parent.mkdir(parents=True)
        destino.write_bytes(z.read(f"Report/StaticResources/SharedResources/BaseThemes/{tema}.json"))
    base["resourcePackages"] = [p for p in base["resourcePackages"] if p["name"] == "SharedResources"]
    escrever(d / "report.json", base)
    escrever(REL / "definition.pbir", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
                                       "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NOME}.SemanticModel"}}})
    plataforma(REL, "Report")


def recriar():
    for p in (REL, MOD):
        if p.exists():
            shutil.rmtree(p)
    modelo()
    relatorio()
    escrever(RAIZ / f"{NOME}.pbip", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
                                     "version": "1.0", "artifacts": [{"report": {"path": f"{NOME}.Report"}}], "settings": {"enableAutoRecovery": True}})
    print("projeto criado:", RAIZ / f"{NOME}.pbip", "| páginas:", len(paginas), "| visuais:", sum(len(p[2]) for p in paginas))


if __name__ == "__main__":
    import sys
    ATIVA = int(sys.argv[sys.argv.index("--pagina") + 1]) - 1 if "--pagina" in sys.argv else 0   # página que abre primeiro
    recriar()
