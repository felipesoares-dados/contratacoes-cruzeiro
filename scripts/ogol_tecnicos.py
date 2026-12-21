"""Quem treinava o Cruzeiro em cada jogo (2024 a 2026), a partir das páginas de jogos de cada técnico no ogol.

Lê a lista de técnicos do clube, pega os que têm passagem de 2024 em diante e, para cada um, a página de jogos de cada temporada.
Saída: dados/brutos/ogol_tecnicos_jogos.csv (tecnico, data, competicao, adversario, placar, resultado).
Depois confere com a lista de jogos do time: datas sem técnico ficam listadas no fim.
Espera 3 s entre páginas; robots.txt do ogol permite.
"""
import re
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

PASTA = Path(__file__).resolve().parents[1]
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) estudo-contratacoes-cruzeiro", "Accept-Language": "pt-BR,pt;q=0.9"}
BASE = "https://www.ogol.com.br"


def pegar(s, url):
    r = s.get(url, timeout=40)
    time.sleep(3)
    if "cloudflare" in r.text[:3000].lower() and "<table" not in r.text:
        raise SystemExit("Cloudflare pediu verificação: parando.")
    return BeautifulSoup(r.text, "lxml")


def main():
    s = requests.Session()
    s.headers.update(H)
    sopa = pegar(s, f"{BASE}/equipe/cruzeiro/treinadores")
    tecnicos = {}
    for tr in sopa.find_all("table")[3].find_all("tr")[1:]:
        c = [x.get_text(" ", strip=True) for x in tr.find_all("td")]
        if len(c) > 5 and re.search(r"202[4-6]", c[1]):
            href = next((a["href"] for a in tr.find_all("a", href=True) if "/treinador/" in a["href"]), None)
            if href:
                tecnicos[re.sub(r"\s*\[.*", "", c[1])] = href
    print("técnicos com passagem de 2024 em diante:", list(tecnicos))

    time_ = pd.read_csv(PASTA / "dados" / "brutos" / "ogol_jogos_cruzeiro.csv")
    datas_time = dict(zip(time_.data, time_.adversario))
    linhas = []
    for nome, href in tecnicos.items():
        base_url = f"{BASE}{href}/jogos-realizados?grp=1&epoca_id=%d&page=%d"
        for ano in (2024, 2025, 2026):
            n = 0
            for pag in range(1, 6):
                sopa = pegar(s, base_url % (ano - 1871, pag))
                achou = 0
                for tr in sopa.find_all("tr"):
                    c = [x.get_text(" ", strip=True) for x in tr.find_all("td")]
                    if len(c) >= 8 and c[0] in ("V", "E", "D") and re.fullmatch(r"\d{4}-\d\d-\d\d", c[1]):
                        achou += 1
                        if datas_time.get(c[1]) == c[5]:          # só jogos do Cruzeiro (mesma data e adversário)
                            linhas.append({"tecnico": nome, "data": c[1], "competicao": c[7], "adversario": c[5],
                                           "placar": c[6], "resultado": c[0]})
                            n += 1
                if achou == 0:
                    break
            print(f"  {nome} {ano}: {n} jogos pelo Cruzeiro")
    df = pd.DataFrame(linhas).drop_duplicates(["tecnico", "data", "adversario"])
    df.to_csv(PASTA / "dados" / "brutos" / "ogol_tecnicos_jogos.csv", index=False)

    cobertos = set(df.data)
    sem = time_[~time_.data.isin(cobertos)]
    dup = df.groupby("data").tecnico.nunique()
    print("jogos do time:", len(time_), "| com técnico:", time_.data.isin(cobertos).sum(), "| sem técnico:", len(sem))
    print(sem[["data", "competicao", "adversario", "placar"]].to_string(index=False))
    print("datas com mais de um técnico:", dup[dup > 1].index.tolist())


if __name__ == "__main__":
    main()
