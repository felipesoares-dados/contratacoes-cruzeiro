"""Teste curto da API-Football (4 consultas): a chave funciona? o plano grátis cobre a Série A 2024-2026 com escalação e minutos?

A chave é lida de C:\\Users\\user\\Futebol-senhas\\api_football.json e NUNCA é impressa.
"""
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

def _ler_chave():
    texto = Path(r"C:\Users\user\Futebol-senhas\api_football.json").read_text(encoding="utf-8-sig").strip()
    if texto.startswith("{"):                      # formato {"key": "..."}
        return json.loads(texto)["key"].strip()
    return texto                                   # só a chave, sem JSON


CHAVE = _ler_chave()
BASE = "https://v3.football.api-sports.io/"
SAIDA = Path(__file__).resolve().parents[1] / "dados" / "brutos" / "api_football"
SAIDA.mkdir(parents=True, exist_ok=True)


def chamar(rota, **params):
    url = BASE + rota + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={"x-apisports-key": CHAVE, "User-Agent": "estudo-contratacoes"})
    with urllib.request.urlopen(req, timeout=40) as r:
        restante = r.headers.get("x-ratelimit-requests-remaining")
        dados = json.loads(r.read().decode("utf-8"))
    return dados, restante


def main():
    d, _ = chamar("status")
    conta = d.get("response") or {}
    print("status:", d.get("errors"), "| plano:", (conta.get("subscription") or {}).get("plan"),
          "| consultas hoje:", (conta.get("requests") or {}).get("current"), "/", (conta.get("requests") or {}).get("limit_day"))

    d, rest = chamar("leagues", id=71)
    print("leagues errors:", d.get("errors"), "| restantes:", rest)
    for liga in d.get("response", []):
        for s in liga["seasons"]:
            if s["year"] >= 2023:
                c = s["coverage"]
                print(" ", s["year"], "atual" if s["current"] else "", "| escalações:", c["fixtures"]["lineups"],
                      "| stats jogador:", c["fixtures"]["statistics_players"], "| eventos:", c["fixtures"]["events"])

    cruzeiro = None
    for temporada in (2024, 2025, 2026):
        d, rest = chamar("teams", league=71, season=temporada)
        print("teams", temporada, "errors:", d.get("errors"), "| times:", len(d.get("response", [])), "| restantes:", rest)
        if d.get("response") and not cruzeiro:
            for t in d["response"]:
                if t["team"]["name"].lower().startswith("cruzeiro"):
                    cruzeiro = t["team"]["id"]
        if cruzeiro:
            break
    if not cruzeiro:
        print("Cruzeiro não encontrado; encerrando o teste.")
        return
    print("id do Cruzeiro:", cruzeiro)

    d, rest = chamar("fixtures", league=71, season=temporada, team=cruzeiro)
    jogos = d.get("response", [])
    print("fixtures errors:", d.get("errors"), "| jogos:", len(jogos), "| restantes:", rest)
    (SAIDA / f"fixtures_cruzeiro_{temporada}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    ok = [j for j in jogos if j["fixture"]["status"]["short"] == "FT"]
    if not ok:
        return
    fid = ok[0]["fixture"]["id"]
    d, rest = chamar("fixtures/players", fixture=fid)
    print("fixtures/players errors:", d.get("errors"), "| restantes:", rest)
    for time in d.get("response", [])[:2]:
        j = time["players"][0]
        est = j["statistics"][0]["games"]
        print(" ", time["team"]["name"], "| jogadores:", len(time["players"]), "| exemplo:", j["player"]["name"],
              "minutos:", est.get("minutes"), "nota:", est.get("rating"), "titular:", not est.get("substitute"))


if __name__ == "__main__":
    sys.exit(main())
