"""Coleta no ogol os jogadores que o Artur Jorge usou em cada clube (Braga, Botafogo, Al-Rayyan, Cruzeiro).

1. Jogos dele por temporada: dados/brutos/ogol_artur/jogos_artur_jorge.csv (já coletado; clube definido pela competição e pela data).
2. Elenco de cada clube-temporada (página jogadores?epoca_stats_id=): dados/brutos/ogol_artur/elenco.csv
3. Jogos de cada jogador na temporada (mesma leitura do ogol_jogos.ler_pagina): dados/brutos/ogol_artur/jogos/<id>_<epoca>.csv
4. Perfil de cada jogador (nascimento, nacionalidade, posição, pé, altura): dados/brutos/ogol_artur/perfil.csv
Retomável: o que já existe é pulado. Espera 3 s entre páginas; robots.txt do ogol permite. Se a Cloudflare aparecer, PARA.
Uso: python -X utf8 scripts/coletar_artur_jorge.py
"""
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ogol_jogos as og  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
OUT = PASTA / "dados" / "brutos" / "ogol_artur"
BASE = "https://www.ogol.com.br"
ESPERA = 3.0

# clube-temporada: (clube, rótulo, epoca_id, caminho do clube no ogol)
CLUBES = [
    ("Braga", "2022/23", 152, "sc-braga"),
    ("Braga", "2023/24", 153, "sc-braga"),
    ("Botafogo", "2024", 153, "botafogo"),
    ("Al-Rayyan", "2024/25", 154, "al-rayyan/3932"),
    ("Al-Rayyan", "2025/26", 155, "al-rayyan/3932"),
    ("Cruzeiro", "2026", 155, "cruzeiro"),
]


def clube_do_jogo(competicao: str, data: str) -> str:
    c = competicao
    if re.search(r"AFC|Catar|QSL|Emir", c):
        return "Al-Rayyan"
    if re.search(r"Português|Portugal|Allianz|Conference|Europa League|UEFA", c):
        return "Braga"
    return "Botafogo" if data < "2025-06-01" else "Cruzeiro"      # Intercontinental, Brasileirão, Libertadores, Copa do Brasil


class Cloudflare(Exception):
    pass


def pegar(sessao, url):
    r = sessao.get(url, timeout=40)
    time.sleep(ESPERA)
    if "cloudflare" in r.text[:3000].lower() and "<table" not in r.text:
        raise Cloudflare(url)
    return r.text


def elenco(sessao):
    arq = OUT / "elenco.csv"
    if arq.exists():
        return pd.read_csv(arq)
    linhas = []
    for clube, rot, ep, caminho in CLUBES:
        html = None
        for cam in (caminho, caminho.split("/")[0]):
            html = pegar(sessao, f"{BASE}/equipe/{cam}/jogadores?epoca_stats_id={ep}")
            sopa = BeautifulSoup(html, "lxml")
            tb = max(sopa.find_all("table"), key=lambda t: len(t.find_all("tr")))
            if len(tb.find_all("tr")) > 8:
                break
        n = 0
        for tr in tb.find_all("tr")[1:]:
            c = [x.get_text(" ", strip=True) for x in tr.find_all("td")]
            a = next((a["href"] for a in tr.find_all("a", href=True) if a["href"].startswith("/jogador/")), None)
            if a and len(c) >= 10 and c[4].isdigit():
                n += 1
                linhas.append({"clube": clube, "temporada": rot, "epoca": ep, "jogador": c[2], "posicao_ogol": c[3],
                               "jogos_temp": int(c[4]), "minutos_temp": int(c[9]) if c[9].isdigit() else 0,
                               "link": BASE + a})
        print(f"elenco {clube} {rot}: {n} jogadores")
    df = pd.DataFrame(linhas)
    df.to_csv(arq, index=False)
    return df


def jogos_jogadores(sessao, el):
    pasta = OUT / "jogos"
    pasta.mkdir(exist_ok=True)
    pares = el[["jogador", "link", "epoca"]].drop_duplicates(["link", "epoca"])
    pend = [r for r in pares.to_dict("records") if not (pasta / f"{r['link'].rstrip('/').split('/')[-1]}_{r['epoca']}.csv").exists()]
    print(f"jogos por jogador: {len(pares)} páginas, {len(pend)} pendentes")
    for i, r in enumerate(pend, 1):
        jid = r["link"].rstrip("/").split("/")[-1]
        df = res = None
        for t in range(3):
            html = pegar(sessao, f"{r['link']}/jogos?epoca_id={r['epoca']}")
            df, res = og.ler_pagina(html, r["jogador"], r["link"], r["epoca"])
            if df is not None:
                break
            time.sleep(ESPERA * (t + 1))
        if df is None:
            print(f"  [{i}/{len(pend)}] {r['jogador']} {r['epoca']}: {res}")
            continue
        df.to_csv(pasta / f"{jid}_{r['epoca']}.csv", index=False)
        if i % 20 == 0 or not res["ok"]:
            print(f"  [{i}/{len(pend)}] {r['jogador']} {r['epoca']}: {len(df)} linhas | {'ok' if res['ok'] else 'DIVERGE ' + str(res)}")


def perfis(sessao, el):
    arq = OUT / "perfil.csv"
    feito = pd.read_csv(arq) if arq.exists() else pd.DataFrame(columns=["link"])
    links = [l for l in el.link.drop_duplicates() if l not in set(feito.link)]
    print(f"perfis: {len(links)} pendentes")
    novos = []
    for i, l in enumerate(links, 1):
        t = BeautifulSoup(pegar(sessao, l), "html.parser").get_text(" ", strip=True)
        nasc = re.search(r"Data de Nascimento (\d{4}-\d\d-\d\d)", t)
        nac = re.search(r"Nacionalidade (.+?) País de Nascimento", t)
        pos = re.search(r"Posição (.+?) Pé preferencial", t)
        pe = re.search(r"Pé preferencial (\w+)", t)
        alt = re.search(r"(\d{3}) cm", t)
        novos.append({"link": l, "nascimento": nasc.group(1) if nasc else None, "nacionalidade": nac.group(1).strip() if nac else None,
                      "posicao_perfil": pos.group(1).strip() if pos else None, "pe": pe.group(1) if pe else None,
                      "altura_cm": int(alt.group(1)) if alt else None})
        if i % 25 == 0:
            pd.concat([feito, pd.DataFrame(novos)]).to_csv(arq, index=False)
            print(f"  perfis {i}/{len(links)}")
    if novos:
        pd.concat([feito, pd.DataFrame(novos)]).to_csv(arq, index=False)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers.update(og.HEADERS)
    try:
        el = elenco(s)
        print(el.groupby(["clube", "temporada"]).size().to_string())
        jogos_jogadores(s, el)
        perfis(s, el)
    except Cloudflare as e:
        print("Cloudflare pediu verificação em", e, "- parando; rode de novo mais tarde.")
        return
    print("coleta concluída")


if __name__ == "__main__":
    main()
