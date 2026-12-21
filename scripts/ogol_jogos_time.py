"""Lista completa de jogos do Cruzeiro (2024 a 2026) a partir da página 'todos os jogos' do ogol.

Serve de base para as métricas (presença = jogos do jogador ÷ jogos do time) e para o "com e sem o jogador".
Saída: dados/brutos/ogol_jogos_cruzeiro.csv. Espera 3 s entre páginas; robots.txt do ogol permite.
"""
import re
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

PASTA = Path(__file__).resolve().parents[1]
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) estudo-contratacoes-cruzeiro", "Accept-Language": "pt-BR,pt;q=0.9"}
URL = ("https://www.ogol.com.br/equipe/cruzeiro/todos-os-jogos?grp=1&ond=&compet_id_jogos=0&epoca_id={epoca}"
       "&ano={ano}&ano_fim={ano}&type=year&epoca_id_fim=0&comfim=0&page={pag}")


def main():
    s = requests.Session()
    s.headers.update(HEADERS)
    linhas = []
    for ano in (2024, 2025, 2026):
        for pag in range(1, 6):
            r = s.get(URL.format(epoca=ano - 1871, ano=ano, pag=pag), timeout=40)
            time.sleep(3)
            sopa = BeautifulSoup(r.text, "lxml")
            if "cloudflare" in r.text[:3000].lower() and not sopa.find_all("table"):
                raise SystemExit("Cloudflare pediu verificação: parando.")
            novas = 0
            for tr in sopa.find_all("tr"):
                c = [x.get_text(" ", strip=True) for x in tr.find_all("td")]
                if len(c) >= 9 and re.fullmatch(r"\d{4}-\d\d-\d\d", c[1]) and c[0] in ("V", "E", "D"):
                    linhas.append({"data": c[1], "hora": c[2], "lado": c[3].strip("()"), "adversario": c[5], "placar": c[6],
                                   "competicao": c[7], "fase": c[8], "resultado": c[0]})
                    novas += 1
            print(ano, "página", pag, "->", novas, "jogos")
            if novas == 0:
                break
    df = pd.DataFrame(linhas).drop_duplicates(["data", "adversario", "competicao"]).sort_values("data")
    df.to_csv(PASTA / "dados" / "brutos" / "ogol_jogos_cruzeiro.csv", index=False)
    print(len(df), "jogos |", df.data.min(), "a", df.data.max())
    print(df.groupby(df.data.str[:4]).size().to_dict())


if __name__ == "__main__":
    main()
