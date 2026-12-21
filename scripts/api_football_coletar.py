"""Coleta, jogo a jogo, a escalação/minutos/nota de todos os jogadores nos jogos do Cruzeiro desde 28/04/2024.

- Plano grátis da API-Football: 100 consultas por dia. O script guarda cada resposta em dados/brutos/api_football/
  e pula o que já foi baixado; rode de novo no dia seguinte para continuar.
- Para antes de gastar tudo (RESERVA consultas ficam de sobra) e espera entre consultas (limite por minuto).
- A chave é lida do arquivo fora do OneDrive e nunca é impressa.
"""
import json
import sys
import time
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from api_football_teste import SAIDA, chamar  # noqa: E402

CRUZEIRO = 135
TEMPORADAS = (2024, 2025, 2026)
DESDE = "2024-04-28"
RESERVA = 2
ESPERA = 6.5                   # segundos entre consultas (plano grátis: ~10 por minuto)
FINALIZADOS = {"FT", "AET", "PEN"}


def chamar_com_calma(rota, **params):
    for tentativa in range(3):
        try:
            dados, restante = chamar(rota, **params)
        except urllib.error.HTTPError as e:
            print("  HTTP", e.code, "em", rota, params)
            time.sleep(30)
            continue
        erros = dados.get("errors")
        texto = json.dumps(erros, ensure_ascii=False) if erros else ""
        if "rateLimit" in texto or "too many" in texto.lower():
            print("  limite por minuto; esperando 65 s")
            time.sleep(65)
            continue
        time.sleep(ESPERA)
        return dados, (int(restante) if restante is not None else None)
    return {"errors": "falhou 3 vezes", "response": []}, None


def main():
    restante = None
    todos = []
    for s in TEMPORADAS:
        arq = SAIDA / f"fixtures_todos_{s}.json"
        if arq.exists():
            dados = json.loads(arq.read_text(encoding="utf-8"))
        else:
            dados, restante = chamar_com_calma("fixtures", team=CRUZEIRO, season=s)
            if dados.get("errors"):
                print("fixtures", s, "->", dados["errors"])
                continue
            arq.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        todos += dados.get("response", [])
    jogos = [j for j in todos
             if j["fixture"]["status"]["short"] in FINALIZADOS
             and j["fixture"]["date"][:10] >= DESDE
             and "friendl" not in j["league"]["name"].lower()]
    jogos.sort(key=lambda j: j["fixture"]["date"])
    print("jogos finalizados desde", DESDE, "(sem amistosos):", len(jogos))

    novos = 0
    for j in jogos:
        fid = j["fixture"]["id"]
        arq = SAIDA / f"players_{fid}.json"
        if arq.exists():
            continue
        if restante is not None and restante <= RESERVA:
            print("Parando: sobraram", restante, "consultas hoje.")
            break
        dados, restante = chamar_com_calma("fixtures/players", fixture=fid)
        if dados.get("errors") or not dados.get("response"):
            print("  sem dados em", fid, j["league"]["name"], j["fixture"]["date"][:10], dados.get("errors"))
            if "request" in json.dumps(dados.get("errors", ""), ensure_ascii=False).lower():
                print("Limite diário atingido.")
                break
            continue
        arq.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        novos += 1
        if novos % 10 == 0:
            print(f"  {novos} jogos baixados; restam {restante} consultas hoje")

    feitos = sum(1 for j in jogos if (SAIDA / f"players_{j['fixture']['id']}.json").exists())
    print(f"RESUMO: {feitos} de {len(jogos)} jogos baixados; {len(jogos) - feitos} pendentes; consultas restantes hoje: {restante}")


if __name__ == "__main__":
    main()
