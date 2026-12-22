"""Coleta em massa da API-Football (plano Pro: 7.500 consultas por dia; o grátis só libera 2022 a 2024).

O que baixa, por liga-temporada (na ordem de PRIORIDADE abaixo):
  1. fixtures?league=&season=          lista de jogos (1 consulta)
  2. fixtures?ids=a-b-c... (até 20)    detalhe completo de 20 jogos por consulta: eventos, escalações com formação,
                                        estatística de time e ESTATÍSTICA DE TODOS OS JOGADORES (passes, duelos, desarmes, dribles...)
                                        -> se a resposta não trouxer 'players', cai para fixtures/players?fixture= (1 por jogo)
  3. players?league=&season=&page=     perfil e totais da temporada de cada jogador (idade, altura, nacionalidade, posição; 20 por página)
  4. injuries?league=&season=          lesões e suspensões (1 consulta)
Só baixa a parte de jogadores das temporadas em que a própria API diz que há cobertura (coverage.statistics_players).

Uso (na pasta do projeto):
  python -X utf8 scripts/api_football_base.py ligas              resolve os ids das ligas, mostra cobertura e custo estimado
  python -X utf8 scripts/api_football_base.py coletar [--max N]  baixa na ordem de prioridade até o limite do dia (ou N consultas)
  python -X utf8 scripts/api_football_base.py converter          monta as tabelas parquet a partir das respostas guardadas
  python -X utf8 scripts/api_football_base.py status             consultas usadas hoje / plano (não gasta consulta)
  python -X utf8 scripts/api_football_base.py vigiar             espera o plano pago, coleta tudo (vários dias se preciso) e converte
Retoma sozinho: cada resposta vira um arquivo .json.gz em dados/brutos/api_football/raw/ e nunca é pedida de novo.
A chave é lida de C:\\Users\\user\\Futebol-senhas\\api_football.json e nunca é impressa.
"""
import gzip
import json
import sys
import time
import urllib.error
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from api_football_teste import chamar  # noqa: E402  (lê a chave sem imprimir)

PASTA = Path(__file__).resolve().parents[1]
RAIZ = PASTA / "dados" / "brutos" / "api_football"
RAW = RAIZ / "raw"
TAB = PASTA / "dados" / "api_football"           # tabelas parquet prontas para análise
RESERVA = 20                                     # consultas que sobram no fim do dia (para testes manuais)
FINALIZADOS = {"FT", "AET", "PEN"}

# (prioridade, país na API, nome da liga na API, temporadas). Temporada = ano em que COMEÇA (Europa 2024 = 2024/25).
PRIORIDADE = [
    (1, "Brazil", "Serie A", [2026, 2025, 2024, 2023, 2022, 2021, 2020, 2019, 2018]),   # 2018-2021: contratações antigas (Passo 06)
    (1, "Brazil", "Serie B", [2026, 2025, 2024, 2023, 2022, 2021, 2020]),
    (1, "World", "CONMEBOL Libertadores", [2026, 2025, 2024, 2023, 2022]),
    (1, "World", "CONMEBOL Sudamericana", [2026, 2025, 2024, 2023, 2022]),
    (1, "Brazil", "Copa Do Brasil", [2026, 2025, 2024, 2023, 2022]),
    (1, "Brazil", "Mineiro - 1", [2026, 2025, 2024]),
    (1, "Portugal", "Primeira Liga", [2023, 2022, 2024, 2025, 2026, 2021]),     # Braga do Artur: 2022/23 e 2023/24
    (1, "Qatar", "Stars League", [2024, 2025, 2026]),                    # Al-Rayyan do Artur: 2024/25 e 2025/26
    # categorias de base (sem estatística individual na API: jogos, eventos, escalações quando houver e totais por jogador)
    (1, "Brazil", "Brasileiro U20 A", [2026, 2025, 2024]),
    (1, "Brazil", "Brasileiro U20 B", [2026, 2025]),
    (1, "Brazil", "Brasileiro U17", [2025, 2024]),
    (1, "Brazil", "Copa do Brasil U20", [2026, 2025, 2024]),
    (1, "Brazil", "Copa do Brasil U17", [2025]),
    (1, "Brazil", "São Paulo Youth Cup", [2026, 2025, 2024]),
    (1, "Brazil", "Mineiro U20", [2026, 2025, 2024]),
    (1, "Brazil", "Paulista - U20", [2026, 2025, 2024]),
    (1, "Brazil", "Carioca U20", [2026, 2025, 2024]),
    # Carioca (principal) e Série D: estudo à parte
    (2, "Brazil", "Carioca - 1", [2026, 2025, 2024, 2023, 2022]),
    (2, "Brazil", "Serie D", [2025]),
    (1, "World", "CONMEBOL Libertadores U20", [2026, 2025, 2024]),
    (2, "Argentina", "Liga Profesional Argentina", [2026, 2025, 2024, 2023, 2022]),
    (2, "Uruguay", "Primera División", [2026, 2025, 2024, 2023, 2022]),
    (2, "Colombia", "Primera A", [2026, 2025, 2024, 2023, 2022]),
    (2, "Ecuador", "Liga Pro", [2026, 2025, 2024, 2023, 2022]),
    (2, "Paraguay", "Division Profesional", [2026, 2025, 2024, 2023, 2022]),
    (2, "Chile", "Primera División", [2026, 2025, 2024, 2023, 2022]),
    (2, "Brazil", "Serie C", [2026, 2025]),
    (2, "Portugal", "Segunda Liga", [2025, 2026, 2024, 2023, 2022]),
    (3, "England", "Premier League", [2026, 2025, 2024, 2023, 2022]),
    (3, "Spain", "La Liga", [2026, 2025, 2024, 2023, 2022]),
    (3, "Italy", "Serie A", [2026, 2025, 2024, 2023, 2022]),
    (3, "Germany", "Bundesliga", [2026, 2025, 2024, 2023, 2022]),
    (3, "France", "Ligue 1", [2026, 2025, 2024, 2023, 2022]),
    (3, "Netherlands", "Eredivisie", [2026, 2025, 2024, 2023, 2022]),
    (3, "Belgium", "Jupiler Pro League", [2026, 2025, 2024, 2023, 2022]),
    (3, "Saudi-Arabia", "Pro League", [2026, 2025, 2024, 2023, 2022]),
    # mercados onde jogadores formados no Brasil fazem carreira (destino da base e pares para o nível das ligas)
    (3, "Turkey", "Süper Lig", [2026, 2025, 2024, 2023, 2022]),
    (3, "Greece", "Super League 1", [2026, 2025, 2024, 2023, 2022]),
    (3, "Ukraine", "Premier League", [2026, 2025, 2024, 2023, 2022]),
    (3, "Russia", "Premier League", [2026, 2025, 2024, 2023, 2022]),
    (3, "Japan", "J1 League", [2026, 2025, 2024, 2023, 2022]),
    (3, "USA", "Major League Soccer", [2026, 2025, 2024, 2023, 2022]),
    (3, "Mexico", "Liga MX", [2026, 2025, 2024, 2023, 2022]),
    (3, "Peru", "Primera División", [2026, 2025, 2024, 2023, 2022]),
    (3, "England", "Premier League 2 Division One", [2026, 2025]),
    (3, "Italy", "Campionato Primavera - 1", [2026, 2025]),
    (3, "Germany", "U19 Bundesliga", [2026, 2025]),
    (3, "Portugal", "Júniores U19", [2026, 2025]),
    (3, "Portugal", "Liga Revelação U23", [2026, 2025]),
]
# transferências (1 consulta por clube, todo o histórico do clube): clubes que jogaram estas ligas nas temporadas baixadas
TRANSFERENCIAS_LIGAS = {71, 72}                  # Série A e Série B


# ---------------------------------------------------------------- consultas com cache e controle de limite
class LimiteDoDia(Exception):
    pass


class Api:
    def __init__(self, maximo=None):
        self.restante = None              # consultas restantes no dia (cabeçalho da resposta)
        self.usadas = 0
        self.maximo = maximo              # teto desta execução (--max)
        self.espera = 0.25
        self.sem_ids = False              # vira True se o plano recusar fixtures?ids

    def arquivo(self, rota, params):
        chave = "_".join(f"{k}-{v}" for k, v in sorted(params.items())).replace("/", "-")
        return RAW / rota.replace("/", "_") / f"{chave}.json.gz"

    def get(self, rota, **params):
        arq = self.arquivo(rota, params)
        if arq.exists():
            return json.loads(gzip.decompress(arq.read_bytes()).decode("utf-8"))
        if self.maximo is not None and self.usadas >= self.maximo:
            raise LimiteDoDia(f"teto desta execução ({self.maximo}) atingido")
        if self.restante is not None and self.restante <= RESERVA:
            raise LimiteDoDia(f"sobraram {self.restante} consultas hoje")
        for tentativa in range(4):
            try:
                dados, restante = chamar(rota, **params)
            except urllib.error.HTTPError as e:
                print(f"  HTTP {e.code} em {rota} {params}; nova tentativa em 30 s", flush=True)
                time.sleep(30)
                continue
            except Exception as e:                        # rede
                print(f"  erro de rede em {rota}: {e}; nova tentativa em 30 s", flush=True)
                time.sleep(30)
                continue
            self.usadas += 1
            if restante is not None:
                self.restante = int(restante)
            erros = json.dumps(dados.get("errors") or "", ensure_ascii=False)
            if "rateLimit" in erros or "Too many" in erros:
                print("  limite por minuto; esperando 61 s", flush=True)
                time.sleep(61)
                continue
            if "requests" in erros.lower() and "day" in erros.lower() or "reached the request limit" in erros.lower():
                raise LimiteDoDia("a API avisou que o limite do dia acabou")
            if dados.get("errors") and erros not in ('""', "[]", "{}"):
                if "do not have access" in erros or "plan" in erros.lower():
                    raise PermissionError(erros)               # temporada fora do plano: não grava
                print(f"  aviso da API em {rota} {params}: {erros}", flush=True)
            arq.parent.mkdir(parents=True, exist_ok=True)
            arq.write_bytes(gzip.compress(json.dumps(dados, ensure_ascii=False).encode("utf-8"), 9))
            time.sleep(self.espera)
            return dados
        raise RuntimeError(f"{rota} {params} falhou 4 vezes")


# ---------------------------------------------------------------- ligas
def resolver_ligas(api):
    """Acha o id de cada liga e a cobertura por temporada (1 consulta por país, guardada em cache)."""
    plano = []
    for prio, pais, nome, temporadas in PRIORIDADE:
        d = api.get("leagues", country=pais) if pais != "World" else api.get("leagues", search=nome.replace("CONMEBOL ", "").split()[0])
        achou = [x for x in d.get("response", []) if x["league"]["name"].lower() == nome.lower()]
        if not achou:
            nomes = sorted({x["league"]["name"] for x in d.get("response", [])})
            print(f"  NÃO ACHEI '{nome}' ({pais}). Nomes disponíveis: {nomes[:40]}")
            continue
        lg = achou[0]
        cob = {s["year"]: s["coverage"] for s in lg["seasons"]}
        for t in temporadas:
            c = cob.get(t)
            plano.append({"prioridade": prio, "pais": pais, "liga": nome, "liga_id": lg["league"]["id"], "temporada": t,
                          "existe": c is not None,
                          "stats_jogadores": bool(c and c["fixtures"]["statistics_players"]),
                          "escalacoes": bool(c and c["fixtures"]["lineups"]), "eventos": bool(c and c["fixtures"]["events"]),
                          "lesoes": bool(c and c.get("injuries")), "jogadores": bool(c and c.get("players"))})
    return pd.DataFrame(plano)


def ligas():
    api = Api()
    p = resolver_ligas(api)
    p.to_csv(RAIZ / "plano_ligas.csv", index=False)
    pd.set_option("display.width", 200)
    print(p.to_string(index=False))
    n = p[p.existe]
    # custo estimado por liga-temporada: lista (1) + detalhes + ~58 páginas de jogadores (Série A 2024 = 58) + lesões (1)
    jogos = n.liga.map(lambda x: 380 if x in ("Serie A", "Serie B", "Premier League", "La Liga", "Ligue 1") else 300)
    pag = 58 * n.jogadores
    lote = (jogos / 20).where(n.stats_jogadores, 0) + 2 + pag
    um_a_um = jogos.where(n.stats_jogadores, 0) + 2 + pag
    for pr in sorted(n.prioridade.unique()):
        m = n.prioridade == pr
        print(f"prioridade {pr}: {m.sum()} liga-temporadas | ~{lote[m].sum():,.0f} consultas em lote de 20 | ~{um_a_um[m].sum():,.0f} jogo a jogo")
    print(f"TOTAL: ~{lote.sum():,.0f} (lote) a ~{um_a_um.sum():,.0f} (jogo a jogo) consultas; plano Pro = 7.500 por dia")
    print("consultas usadas agora:", api.usadas)


# ---------------------------------------------------------------- coleta
def coletar_liga(api, r):
    lid, t = r["liga_id"], r["temporada"]
    d = api.get("fixtures", league=lid, season=t)
    jogos = [j for j in d.get("response", []) if j["fixture"]["status"]["short"] in FINALIZADOS]
    ids = sorted(j["fixture"]["id"] for j in jogos)
    if r["stats_jogadores"] or r["escalacoes"] or r.get("eventos"):      # eventos = substituições com minuto (minutos na base)
        for k in range(0, len(ids), 20):
            lote = ids[k:k + 20]
            sem = lote if r["stats_jogadores"] else []
            if not api.sem_ids:
                try:
                    det = api.get("fixtures", ids="-".join(map(str, lote)))
                    sem = [x["fixture"]["id"] for x in det.get("response", []) if r["stats_jogadores"] and not x.get("players")]
                except PermissionError as e:
                    if "Ids" not in str(e):
                        raise
                    api.sem_ids = True                        # plano sem o parâmetro ids: daqui em diante, jogo a jogo
                    print("  o plano não aceita fixtures?ids: seguindo jogo a jogo (1 consulta por jogo)", flush=True)
            for fid in sem:                                   # jogo a jogo (ou o lote não trouxe jogadores)
                api.get("fixtures/players", fixture=fid)
    if r["jogadores"]:
        pag, total = 1, 1
        while pag <= total:
            p = api.get("players", league=lid, season=t, page=pag)
            total = (p.get("paging") or {}).get("total", 1) or 1
            pag += 1
    if r["lesoes"]:
        api.get("injuries", league=lid, season=t)
    return len(ids)


def coletar(maximo=None, prioridade_max=3):
    api = Api(maximo)
    p = resolver_ligas(api)
    p.to_csv(RAIZ / "plano_ligas.csv", index=False)
    p = p[p.existe & (p.prioridade <= prioridade_max)].sort_values("prioridade", kind="stable")
    feitas = []
    try:
        for pr in sorted(p.prioridade.unique()):
            for r in p[p.prioridade == pr].to_dict("records"):
                coletar_uma(api, r, feitas)
            if pr == 1:
                coletar_transferencias(api)
    except LimiteDoDia as e:
        print("PAROU:", e, flush=True)
        print(f"RESUMO: {len(feitas)} liga-temporadas completas nesta execução; consultas usadas: {api.usadas}; restam hoje: {api.restante}")
        return False
    print(f"RESUMO: {len(feitas)} liga-temporadas completas nesta execução; consultas usadas: {api.usadas}; restam hoje: {api.restante}")
    return True


def clubes_das_ligas(ligas):
    ids = {}
    for f, d in ler_todos("fixtures"):
        for x in d.get("response", []):
            if x["league"]["id"] in ligas:
                for lado in ("home", "away"):
                    ids[x["teams"][lado]["id"]] = x["teams"][lado]["name"]
    return ids


def coletar_transferencias(api):
    clubes = clubes_das_ligas(TRANSFERENCIAS_LIGAS)
    novos = 0
    for tid in sorted(clubes):
        antes = api.usadas
        api.get("transfers", team=tid)
        novos += api.usadas - antes
    print(f"transferências: {len(clubes)} clubes da Série A/B | {novos} consultas novas | restam hoje: {api.restante}", flush=True)


def coletar_uma(api, r, feitas):
    inicio = api.usadas
    try:
        n = coletar_liga(api, r)
    except PermissionError as e:
        print(f"{r['liga']} {r['temporada']}: fora do plano ({str(e)[:80]})", flush=True)
        return
    feitas.append((r["liga"], r["temporada"]))
    print(f"{r['liga']} {r['temporada']}: {n} jogos | {api.usadas - inicio} consultas novas | restam hoje: {api.restante}", flush=True)


# ---------------------------------------------------------------- tabelas
def ler_todos(rota):
    pasta = RAW / rota.replace("/", "_")
    for f in sorted(pasta.glob("*.json.gz")) if pasta.exists() else []:
        yield f, json.loads(gzip.decompress(f.read_bytes()).decode("utf-8"))


def achatar(prefixo, d, out):
    for k, v in (d or {}).items():
        if isinstance(v, dict):
            achatar(f"{prefixo}{k}_", v, out)
        else:
            out[f"{prefixo}{k}"] = v
    return out


def converter():
    TAB.mkdir(parents=True, exist_ok=True)
    partidas, jog, times, eventos, escal = {}, [], [], [], []

    def jogadores_do(fid, blocos):
        for tm in blocos:
            for pl in tm.get("players", []):
                for st in pl.get("statistics", [])[:1]:
                    jog.append(achatar("", st, {"fixture_id": fid, "team_id": tm["team"]["id"], "team": tm["team"]["name"],
                                                "player_id": pl["player"]["id"], "player": pl["player"]["name"]}))

    for f, d in ler_todos("fixtures"):
        for x in d.get("response", []):
            fx, lg = x["fixture"], x["league"]
            fid = fx["id"]
            partidas[fid] = {"fixture_id": fid, "data": fx["date"], "liga_id": lg["id"], "liga": lg["name"], "pais": lg["country"],
                             "temporada": lg["season"], "rodada": lg.get("round"), "mandante_id": x["teams"]["home"]["id"],
                             "mandante": x["teams"]["home"]["name"], "visitante_id": x["teams"]["away"]["id"],
                             "visitante": x["teams"]["away"]["name"], "gols_m": x["goals"]["home"], "gols_v": x["goals"]["away"],
                             "status": fx["status"]["short"], "arbitro": fx.get("referee"),
                             "tecnico_m": None, "tecnico_v": None, "formacao_m": None, "formacao_v": None}
            if "players" in x:
                jogadores_do(fid, x["players"])
            for tm in x.get("statistics", []):
                linha = {"fixture_id": fid, "team_id": tm["team"]["id"], "team": tm["team"]["name"]}
                for s in tm.get("statistics", []):
                    linha[s["type"]] = s["value"]
                times.append(linha)
            for ev in x.get("events", []):
                eventos.append({"fixture_id": fid, "minuto": ev["time"]["elapsed"], "acrescimo": ev["time"]["extra"],
                                "team_id": ev["team"]["id"], "player_id": ev["player"]["id"], "player": ev["player"]["name"],
                                "assist_id": ev["assist"]["id"], "tipo": ev["type"], "detalhe": ev["detail"]})
            for k, lu in enumerate(x.get("lineups", [])):
                lado = "m" if lu["team"]["id"] == x["teams"]["home"]["id"] else "v"
                partidas[fid][f"formacao_{lado}"] = lu.get("formation")
                partidas[fid][f"tecnico_{lado}"] = (lu.get("coach") or {}).get("name")
                for tipo in ("startXI", "substitutes"):
                    for pl in lu.get(tipo, []):
                        p = pl["player"]
                        escal.append({"fixture_id": fid, "team_id": lu["team"]["id"], "titular": tipo == "startXI",
                                      "player_id": p["id"], "player": p["name"], "numero": p["number"], "pos": p["pos"], "grid": p["grid"]})
    vistos = {(r["fixture_id"], r["player_id"]) for r in jog}
    for f, d in ler_todos("fixtures/players"):
        fid = int(f.stem.split("-")[-1].split(".")[0])
        antes = len(jog)
        jogadores_do(fid, d.get("response", []))
        jog[antes:] = [r for r in jog[antes:] if (r["fixture_id"], r["player_id"]) not in vistos]

    temporada = []
    for f, d in ler_todos("players"):
        for x in d.get("response", []):
            pl = x["player"]
            base = {k: pl.get(k) for k in ["id", "name", "firstname", "lastname", "age", "nationality", "height", "weight", "injured"]}
            base["nascimento"] = (pl.get("birth") or {}).get("date")
            for st in x.get("statistics", []):
                temporada.append(achatar("", st, dict(base)))
    lesoes = []
    for f, d in ler_todos("injuries"):
        for x in d.get("response", []):
            lesoes.append({"player_id": x["player"]["id"], "player": x["player"]["name"], "tipo": x["player"].get("type"),
                           "motivo": x["player"].get("reason"), "team_id": x["team"]["id"], "team": x["team"]["name"],
                           "fixture_id": x["fixture"]["id"], "data": x["fixture"]["date"], "liga_id": x["league"]["id"],
                           "temporada": x["league"]["season"]})

    transf = []
    for f, d in ler_todos("transfers"):
        for x in d.get("response", []):
            for t in x.get("transfers", []):
                transf.append({"player_id": x["player"]["id"], "player": x["player"]["name"], "data": t.get("date"), "tipo": t.get("type"),
                               "de_id": (t["teams"]["out"] or {}).get("id"), "de": (t["teams"]["out"] or {}).get("name"),
                               "para_id": (t["teams"]["in"] or {}).get("id"), "para": (t["teams"]["in"] or {}).get("name")})
    transf = pd.DataFrame(transf).drop_duplicates() if transf else pd.DataFrame()

    saidas = {"transferencias": transf, "partidas": pd.DataFrame(list(partidas.values())), "jogadores_partida": pd.DataFrame(jog),
              "estatisticas_time": pd.DataFrame(times), "eventos": pd.DataFrame(eventos), "escalacoes": pd.DataFrame(escal),
              "jogadores_temporada": pd.DataFrame(temporada), "lesoes": pd.DataFrame(lesoes)}
    for nome, df in saidas.items():
        if df.empty:
            print(f"{nome}: vazio"); continue
        for c in df.columns:                              # colunas mistas (número e texto) viram texto, para o parquet aceitar
            if df[c].dtype == object:
                df[c] = df[c].map(lambda v: None if v is None else str(v))
        arq = TAB / f"{nome}.parquet"
        df.to_parquet(arq, compression="zstd", compression_level=19, index=False)
        volta = pd.read_parquet(arq)
        ok = volta.shape == df.shape
        print(f"{nome}: {len(df):,} linhas x {df.shape[1]} colunas -> {arq.name} ({arq.stat().st_size/1e6:.1f} MB) conferido: {ok}")


def plano_atual():
    d, _ = chamar("status")
    c = d.get("response") or {}
    return (c.get("subscription") or {}).get("plan"), (c.get("requests") or {}).get("current"), (c.get("requests") or {}).get("limit_day")


def vigiar():
    """Espera o plano pago aparecer (checa /status a cada 10 min, não gasta consulta), coleta tudo e, se a cota do dia acabar,
    espera a virada da cota (00:05 UTC = 21:05 de Brasília) e continua até terminar. Depois monta as tabelas."""
    from datetime import datetime, timedelta, timezone
    agora = lambda: datetime.now().strftime("%d/%m %H:%M")
    while True:
        try:
            plano, usadas, limite = plano_atual()
        except Exception as e:
            print(agora(), "status falhou:", e, "| nova tentativa em 10 min", flush=True); time.sleep(600); continue
        if not plano or plano.lower() == "free":
            print(agora(), f"plano {plano} ({usadas}/{limite}): aguardando o pagamento; nova checagem em 10 min", flush=True)
            time.sleep(600); continue
        print(agora(), f"plano {plano} ativo ({usadas}/{limite} hoje): coletando", flush=True)
        terminou = coletar(None, 3)
        converter()
        if terminou:
            print(agora(), "COLETA COMPLETA. Tabelas em dados/api_football/.", flush=True)
            return
        u = datetime.now(timezone.utc)
        prox = (u + timedelta(days=1)).replace(hour=0, minute=5, second=0, microsecond=0)
        if (prox - u).total_seconds() > 86400:
            prox -= timedelta(days=1)
        print(agora(), f"cota do dia acabou; continuo às {prox.astimezone().strftime('%d/%m %H:%M')} (horário local)", flush=True)
        time.sleep(max(60, (prox - u).total_seconds()))


def status():
    d, _ = chamar("status")                                   # /status não gasta consulta
    c = d.get("response") or {}
    print("plano:", (c.get("subscription") or {}).get("plan"), "| ativo até:", (c.get("subscription") or {}).get("end"),
          "| consultas hoje:", (c.get("requests") or {}).get("current"), "/", (c.get("requests") or {}).get("limit_day"))


if __name__ == "__main__":
    RAIZ.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "ligas":
        ligas()
    elif cmd == "coletar":
        mx = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else None
        pr = int(sys.argv[sys.argv.index("--prioridade") + 1]) if "--prioridade" in sys.argv else 3
        coletar(mx, pr)
    elif cmd == "vigiar":
        vigiar()
    elif cmd == "converter":
        converter()
    else:
        status()
