"""Estatísticas de TIME por partida no ogol (bloco "Estatísticas Partida": xG, posse, chutes, passes, cruzamentos, duelos...).

Partidas: todos os jogos do Cruzeiro 2024-2026 + os jogos do Artur Jorge no Braga, Botafogo e Al-Rayyan (datas de jogos_artur_jorge.csv).
Saída em dados/brutos/partidas/: lista_partidas.csv, partidas_cache.jsonl (retoma), estatisticas_partidas.csv (uma linha por partida x time x estatística).
Uso: python -X utf8 scripts/ogol_partidas.py [lista|coletar|converter]
Só competições com fornecedor de dados têm o bloco; as outras ficam registradas com tem_estatisticas=False. 3 s entre páginas.
"""
import json, re, sys, time
from pathlib import Path
import pandas as pd, requests
from bs4 import BeautifulSoup

PASTA = Path(__file__).resolve().parent.parent
B = PASTA / "dados" / "brutos"
S = B / "partidas"
CACHE = S / "partidas_cache.jsonl"
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) estudo-contratacoes-cruzeiro", "Accept-Language": "pt-BR"}
URL = ("https://www.ogol.com.br/equipe/{cam}/todos-os-jogos?grp=1&ond=&compet_id_jogos=0&epoca_id={ep}&ano={ano}&ano_fim={ano}"
       "&type=year&epoca_id_fim=0&comfim=0&page={pag}")
TIMES = [("Cruzeiro", "cruzeiro", [2024, 2025, 2026]), ("Botafogo", "botafogo", [2024]),
         ("Braga", "sc-braga", [2022, 2023, 2024]), ("Al-Rayyan", "al-rayyan/3932", [2024, 2025, 2026])]


def get(url):
    r = requests.get(url, headers=H, timeout=40)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}")
    time.sleep(3)
    return r.text


def clube_do_jogo(c, data):                      # mesma regra de coletar_artur_jorge.py
    if re.search(r"AFC|Catar|QSL|Emir", c): return "Al-Rayyan"
    if re.search(r"Português|Portugal|Allianz|Conference|Europa League|UEFA", c): return "Braga"
    return "Botafogo" if data < "2025-06-01" else "Cruzeiro"


def lista():
    S.mkdir(parents=True, exist_ok=True)
    linhas = []
    for clube, cam, anos in TIMES:
        for ano in anos:
            vistos = set()
            for pag in range(1, 8):
                s = BeautifulSoup(get(URL.format(cam=cam, ep=ano - 1871, ano=ano, pag=pag)), "html.parser")
                novos = {}
                for a in s.find_all("a", href=True):
                    m = re.search(r"/jogo/(\d{4}-\d{2}-\d{2})-[^/]+/(\d+)", a["href"])
                    if m and m.group(2) not in vistos:
                        novos[m.group(2)] = m.group(1)
                if not novos:
                    break
                vistos |= set(novos)
                linhas += [{"clube": clube, "id": i, "data": d} for i, d in novos.items()]
            print(clube, ano, len(vistos), "jogos", flush=True)
    d = pd.DataFrame(linhas).drop_duplicates(["clube", "id"])
    a = pd.read_csv(B / "ogol_artur" / "jogos_artur_jorge.csv")
    a["clube"] = [clube_do_jogo(c, dt) for c, dt in zip(a.competicao, a.data)]
    # a data no endereço da partida pode vir 1 dia depois da data da lista do técnico (fuso): tolerância de ±1 dia
    artur = set()
    for c, dt in zip(a.clube, pd.to_datetime(a.data)):
        for k in (-1, 0, 1):
            artur.add((c, (dt + pd.Timedelta(days=k)).strftime("%Y-%m-%d")))
    d["jogo_do_artur"] = [(c, dt) in artur for c, dt in zip(d.clube, d.data)]
    d = d[(d.clube == "Cruzeiro") | d.jogo_do_artur]
    d.to_csv(S / "lista_partidas.csv", index=False)
    print("partidas:", len(d), "| do Artur:", d.jogo_do_artur.sum(), "| Artur esperado:", len(a))
    print(d.groupby("clube").agg(jogos=("id", "count"), artur=("jogo_do_artur", "sum")).to_string())


def partida(i):
    s = BeautifulSoup(get(f"https://www.ogol.com.br/jogo/x/{i}"), "html.parser")
    titulo = s.title.get_text(" ", strip=True) if s.title else ""
    m = re.match(r"(.+?) (\d+)-(\d+) (.+?) \((\d{2}-\d{2}-\d{4})\) :: (.+?) - Estat", titulo)
    r = {"id": i, "titulo": titulo, "mandante": m.group(1) if m else "", "gols_m": m.group(2) if m else "",
         "gols_v": m.group(3) if m else "", "visitante": m.group(4) if m else "", "competicao": m.group(6) if m else "", "stats": []}
    hd = s.find(string=re.compile("Estatísticas Partida"))
    if hd:
        card = hd.find_parent(class_="card-data")
        secao = ""
        for el in card.find_all(["button", "div"]):
            if el.name == "button" and "stats-accordion" in (el.get("class") or []):
                secao = el.get_text(" ", strip=True)
            elif "graph-bar" in (el.get("class") or []):
                nums = [n.get_text(strip=True) for n in el.select(".bar-header .num")]
                tit = el.select_one(".bar-header .bars-title")
                if tit and len(nums) >= 2:
                    r["stats"].append({"secao": secao, "estatistica": tit.get_text(" ", strip=True), "mandante": nums[0], "visitante": nums[-1]})
    r["tem_estatisticas"] = bool(r["stats"])
    return r


def coletar():
    d = pd.read_csv(S / "lista_partidas.csv", dtype=str)
    feitos = {json.loads(l)["id"] for l in CACHE.read_text(encoding="utf-8").splitlines() if l.strip()} if CACHE.exists() else set()
    falta = [i for i in dict.fromkeys(d.id) if i not in feitos]
    print(len(set(d.id)), "partidas;", len(feitos), "já coletadas; faltam", len(falta), flush=True)
    erros = 0
    with CACHE.open("a", encoding="utf-8") as f:
        for k, i in enumerate(falta, 1):
            try:
                f.write(json.dumps(partida(i), ensure_ascii=False) + "\n"); f.flush(); erros = 0
            except Exception as e:
                erros += 1; print("  erro", i, e, flush=True)
                if erros >= 5:
                    print("5 erros seguidos: parando"); break
            if k % 25 == 0:
                print(f"  {k}/{len(falta)}", flush=True)
    converter()


def num(x):
    x = str(x).replace("%", "").replace(",", ".").strip()
    m = re.search(r"-?\d+(\.\d+)?", x)
    return float(m.group(0)) if m else None


def converter():
    lst = pd.read_csv(S / "lista_partidas.csv", dtype=str)
    rows, resumo = [], []
    for l in CACHE.read_text(encoding="utf-8").splitlines():
        if not l.strip():
            continue
        r = json.loads(l)
        resumo.append({k: r[k] for k in ["id", "mandante", "visitante", "gols_m", "gols_v", "competicao", "tem_estatisticas"]})
        for st in r["stats"]:
            rows.append({"id": r["id"], "secao": st["secao"], "estatistica": st["estatistica"],
                         "mandante": num(st["mandante"]), "visitante": num(st["visitante"]), "bruto_m": st["mandante"], "bruto_v": st["visitante"]})
    pd.DataFrame(rows).to_csv(S / "estatisticas_partidas.csv", index=False)
    rs = lst.merge(pd.DataFrame(resumo), on="id", how="left")
    rs.to_csv(S / "partidas_resumo.csv", index=False)
    print("partidas coletadas:", len(resumo), "| com estatísticas:", sum(x["tem_estatisticas"] for x in resumo), "| linhas:", len(rows))
    print(rs.groupby(["clube", "competicao"]).tem_estatisticas.agg(["count", "sum"]).to_string())


if __name__ == "__main__":
    {"lista": lista, "coletar": coletar, "converter": converter}[sys.argv[1]]()
