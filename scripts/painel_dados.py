r"""Dados do painel do Cruzeiro (painel/index.html): as mesmas análises dos Passos 06, 10, 11, 12, 13 e 14, já calculadas.

analisar : jogo a jogo de quem atuou em jogo oficial de 2024 a 2026 (Série A, copas, continentais e Mineiro)
comparar : percentis e valores por temporada (mesma conta de notebooks/src/comparar.py)
parecidos: os 30 mais parecidos de cada jogador do elenco (mesma conta de notebooks/src/gemeos.py)
artur    : perfil do Artur Jorge por posição e candidatos (relatorios/gemeos_cruzeiro.xlsx)
Uso: python scripts/painel_planilha.py (lê o Excel) e depois, no ambiente machine_learning, python -X utf8 scripts/painel_dados.py
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
PASTA = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PASTA / "notebooks"), str(PASTA.parent / "Site_Estudos")]
import fichas as fi                                # noqa: E402  nomes por extenso e correções de código da API
from src import comparar as cp                     # noqa: E402
from src import gemeos as gm                       # noqa: E402

API, CRU, ANOS = fi.API, 135, (2024, 2025, 2026)
METS = [(m, n.replace(" (corrigido pela posse)", "").replace(" (menos é melhor)", "").replace(" da API-Football", ""), g) for g, d in cp.GRUPOS.items() for m, n in d.items()]
FAIXAS = [(0, 15), (16, 30), (31, 45), (46, 60), (61, 75), (76, 200)]
PAIS = {"Brazil": "Brasil", "England": "Inglaterra", "Spain": "Espanha", "Italy": "Itália", "Germany": "Alemanha", "France": "França", "Netherlands": "Holanda", "Saudi-Arabia": "Arábia Saudita",
        "USA": "Estados Unidos", "Greece": "Grécia", "Belgium": "Bélgica", "Turkey": "Turquia", "Ecuador": "Equador", "Colombia": "Colômbia", "Paraguay": "Paraguai", "Uruguay": "Uruguai",
        "Mexico": "México", "Scotland": "Escócia", "Austria": "Áustria", "Switzerland": "Suíça", "Denmark": "Dinamarca", "Poland": "Polônia", "Croatia": "Croácia", "Serbia": "Sérvia",
        "Czech-Republic": "República Tcheca", "Ukraine": "Ucrânia", "Russia": "Rússia", "Japan": "Japão", "South-Korea": "Coreia do Sul", "Bolivia": "Bolívia", "Norway": "Noruega", "Sweden": "Suécia", "Romania": "Romênia"}
CLUBE = {"Vasco DA Gama": "Vasco", "Atletico-MG": "Atlético-MG", "Atletico Paranaense": "Athletico-PR", "Atletico Goianiense": "Atlético-GO", "America Mineiro": "América-MG", "Sao Paulo": "São Paulo",
         "Gremio": "Grêmio", "Vitoria": "Vitória", "Ceara": "Ceará", "Goias": "Goiás", "Cuiaba": "Cuiabá", "Criciuma": "Criciúma", "Avai": "Avaí", "Nautico Recife": "Náutico", "RB Bragantino": "Bragantino",
         "Chapecoense-sc": "Chapecoense", "Operario-PR": "Operário-PR", "Botafogo SP": "Botafogo-SP", "Sport Recife": "Sport", "Fortaleza EC": "Fortaleza", "Gremio Novorizontino": "Novorizontino", "Novorizontino": "Novorizontino",
         "America-RN": "América-RN", "Athletic Club": "Athletic", "Londrina": "Londrina", "Uberlandia": "Uberlândia", "Universidad Catolica": "Universidad Católica", "Union Santa Fe": "Unión Santa Fe", "Tombense": "Tombense",
         "Vitória SC": "Vitória de Guimarães", "Guimaraes": "Vitória de Guimarães", "Huracan": "Huracán", "Newells Old Boys": "Newell's Old Boys"}
fi.NOMES |= {2411: "Fagner", 365287: "Wesley"}
REF: dict = {}
clube = lambda t: CLUBE.get(str(t), str(t))
num = lambda v, c=2: None if v is None or pd.isna(v) else (int(v) if float(v) == int(v) else round(float(v), c))


# ------------------------------------------------------------------------------------------------ analisar
def analisar() -> list[dict]:
    p = pd.read_parquet(API / "partidas.parquet")
    p = p[((p.mandante_id == CRU) | (p.visitante_id == CRU)) & p.temporada.isin(ANOS)].sort_values("data")
    e = pd.read_parquet(API / "eventos.parquet"); e = e[e.fixture_id.isin(p.fixture_id)].copy()
    s = pd.read_parquet(API / "escalacoes.parquet"); s = s[s.fixture_id.isin(p.fixture_id) & (s.team_id == CRU)].copy()
    m = pd.read_parquet(API / "jogadores_partida.parquet", columns=["fixture_id", "team_id", "player_id", "player", "games_minutes", "games_rating"])
    m = m[m.fixture_id.isin(p.fixture_id) & (m.team_id == CRU) & (m.games_minutes.fillna(0) > 0)].copy()
    for d in (s, m):
        d["pid"] = d.player_id.fillna(0).astype(int).replace(fi.MESMO)
    s.loc[(s.pid == 631010) & (s.numero == 12), "pid"] = 25398
    for d in (s, m):
        d.loc[d.pid == 0, "pid"] = -d[d.pid == 0].player.map(lambda t: 1 + sum(map(ord, t)))
    for c in ("player_id", "assist_id"):
        e[c] = e[c].fillna(0).astype(int).replace(fi.MESMO)
    e["disputa"] = (e.minuto == 120) & e.acrescimo.notna() & e.fixture_id.isin(p[p.status == "PEN"].fixture_id)
    e = e[~e.disputa]; e["t"] = e.minuto + e.acrescimo.fillna(0) / 100
    api = m.set_index(["fixture_id", "pid"])
    nomes = {x: fi.NOMES.get(x) or max(g.player.unique(), key=lambda t: ("." not in t, len(t))) for x, g in s.groupby("pid")}
    jog: dict[int, dict] = {}
    difs, lista = [], []
    for q in p.itertuples():
        ev = e[e.fixture_id == q.fixture_id]; casa = q.mandante_id == CRU
        gols = ev[(ev.tipo == "Goal") & (ev.detalhe != "Missed Penalty")].sort_values("t")
        fim = max(90, int(ev.minuto.max() if len(ev) else 90))
        sub, verm = ev[ev.tipo == "subst"].sort_values("t"), ev[(ev.tipo == "Card") & (ev.detalhe == "Red Card")]
        marcos, saldo = [0.0, *gols.t, float(fim)], [0]
        for g in gols.itertuples():
            saldo.append(saldo[-1] + (1 if g.team_id == CRU else -1))
        esc = s[s.fixture_id == q.fixture_id]
        tit = esc[esc.titular & esc.grid.notna()].copy()
        if len(tit):
            tit[["r", "c"]] = tit.grid.str.split(":", expand=True).astype(int)
            R, N = tit.r.max(), tit.groupby("r").c.max()
        for x in esc.itertuples():
            trocas = sub[(sub.player_id == x.pid) | (sub.assist_id == x.pid)].minuto.tolist()
            a = api.loc[(q.fixture_id, x.pid)] if (q.fixture_id, x.pid) in api.index else None
            if not x.titular and not trocas and a is None:
                continue
            ent = 0.0 if x.titular else float(trocas.pop(0)) if trocas else max(0.0, fim - float(a.games_minutes))
            sai = float(trocas[0]) if trocas else float(fim)
            v = verm[verm.player_id == x.pid]
            if len(v):
                sai = min(sai, float(v.minuto.iloc[0]))
            if a is not None:
                difs.append(abs((sai - ent) - float(a.games_minutes))); lista.append((q.fixture_id, q.liga_id, q.temporada, nomes[x.pid], int(x.titular), ent, sai, float(a.games_minutes), fim))
            j = jog.setdefault(x.pid, {"pid": x.pid, "n": nomes[x.pid], "g": 0, "j": []})
            j["g"] += x.pos == "G"
            fx = [max(0.0, min((b if b < 200 else fim), sai) - max(a0 if a0 == 0 else a0 - 1, ent)) for a0, b in FAIXAS]
            pl = [0.0, 0.0, 0.0]
            for k in range(len(marcos) - 1):
                d = min(marcos[k + 1], sai) - max(marcos[k], ent)
                if d > 0:
                    pl[0 if saldo[k] < 0 else 1 if saldo[k] == 0 else 2] += d
            lances = []                                                # [tipo, faixa, placar, parceiro, pênalti]
            for k, g in enumerate(gols.itertuples()):
                if g.team_id != CRU or g.detalhe == "Own Goal" or x.pid not in (g.player_id, g.assist_id):
                    continue
                meu = g.player_id == x.pid; par = g.assist_id if meu else g.player_id
                lances.append(["g" if meu else "a", next(i for i, (a0, b) in enumerate(FAIXAS) if a0 <= g.minuto <= b), 0 if saldo[k] < 0 else 1 if saldo[k] == 0 else 2,
                               nomes.get(par, "") if par else "", int(g.detalhe == "Penalty")])
            pos = None
            if x.titular and isinstance(x.grid, str):
                r, c = map(int, x.grid.split(":")); pos = [round(6 + (r - 1) * 84 / max(1, R - 1)), round(100 * (c - .5) / N[r])]
            gp, gc = (q.gols_m, q.gols_v) if casa else (q.gols_v, q.gols_m)
            nota = pd.to_numeric(a.games_rating, errors="coerce") if a is not None else np.nan
            j["j"].append({"a": int(q.temporada), "d": str(q.data)[:10], "c": fi.COMP[q.liga_id], "v": clube(q.visitante if casa else q.mandante), "h": int(casa), "r": f"{int(gp)} x {int(gc)}", "t": int(x.titular),
                           "m": round(sai - ent), "n": num(nota, 1) or None, "l": lances, "f": [round(v) for v in fx], "p": [round(v) for v in pl], "o": pos,
                           "z": int(bool(x.titular) and sai >= fim and gc == 0)})
    print(f"analisar: {len(jog)} jogadores | minutos contra a API: mediana da diferença {np.median(difs):.1f}, até 3 min em {np.mean(np.array(difs) <= 3):.1%} de {len(difs)}")
    pd.DataFrame(lista, columns="jogo liga ano n tit ent sai api fim".split()).to_csv(PASTA / "painel/conferir_minutos.csv", index=False)
    for j in jog.values():
        j["g"] = int(j["g"] > len(j["j"]) / 2 or j["n"] == "Rafael Cabral")
    return sorted(jog.values(), key=lambda x: fi.slug(x["n"]))


# ------------------------------------------------------------------------------------------------ comparar
def comparar(elenco: set[int]) -> list[dict]:
    t = cp.carregar_temporadas()
    pool, ref = t[t.pool_serie_a], {}
    for f, g in pool.groupby("funcao", observed=True):
        for m, *_ in METS:
            ref[f, m] = REF[f, m] = np.sort(g.loc[~g.fora_ref.str.contains(m, regex=False), f"eq_{m}"].dropna().to_numpy(float))
    br = t[(t.pais == "Brazil") & t.liga.isin(["Serie A", "Serie B"]) & (t.temporada == 2026)]
    ids = set(br.player_id) | (set(t.player_id) & elenco)
    out, ms = [], [m for m, *_ in METS]
    for pid, g in t[t.player_id.isin(ids)].groupby("player_id"):
        if g.minutos.sum() < 450:
            continue
        funcao, posicao = cp._posicao(g)                               # função da carreira, como no original
        E, V, W = (g[[f"{k}{m}" for m in ms]].to_numpy(float) for k in ("eq_", "", "w_"))
        mi, tp, nv = g.minutos.to_numpy(float), g.temporada.to_numpy(int), g.nivel_ajustado.to_numpy(bool)
        linhas = []
        for nome, ano in [("Todas", None)] + [(str(a), a) for a in sorted(set(tp), reverse=True)]:
            k = np.ones(len(g), bool) if ano is None else tp == ano
            pc, vl = [], []
            fu, po = (funcao, posicao) if ano is None or not g[k].funcao.notna().any() else cp._posicao(g[k])   # numa temporada só, vale a função daquela temporada
            for i, m in enumerate(ms):
                xv = []
                for M in (E, V):
                    ok = k & ~np.isnan(M[:, i]) & (W[:, i] > 0)
                    xv.append(float((M[ok, i] * W[ok, i]).sum() / W[ok, i].sum()) if ok.any() else np.nan)
                v, x = ref[fu, m], xv[0]
                pc.append(None if np.isnan(x) or not len(v) else round(100 * float((v > x + 1e-9).mean() if m in cp.INVERTIDAS else (v < x - 1e-9).mean())))
                vl.append(num(xv[1], 1 if m == "passes_p90" else 0 if m.endswith("_pct") else 2))
            linhas.append([nome, round(mi[k].sum()), int(g.jogos.to_numpy()[k].sum()), ", ".join(list(dict.fromkeys(clube(c) for c in cp._clubes(g[k])))[:4]), pc, vl, int(mi[k & nv].sum() >= 0.9 * mi[k].sum()), fu, po])
        ult = g.sort_values(["temporada", "minutos"]).iloc[-1]
        out.append({"pid": int(pid), "n": fi.NOMES.get(int(pid)) or str(ult.jogador), "c": clube(ult.time), "u": int(ult.temporada), "l": "A" if (ult.liga == "Serie A" and ult.pais == "Brazil") else "B" if (ult.liga == "Serie B" and ult.pais == "Brazil") else "",
                    "f": funcao, "o": posicao, "i": None if pd.isna(ult.idade_hoje) else int(ult.idade_hoje), "x": linhas})
    # conferência com a função original: seis pares, carreira toda e uma temporada
    por = {x["pid"]: x for x in out}; am = [10008, 30408, 25618, 414405, 2411, 10089] + [x["pid"] for x in out[::len(out) // 6]][:6]
    for pid in am:
        for ln in por[pid]["x"][:2]:
            if ln[7] != por[pid]["f"]:
                continue
            anos = None if ln[0] == "Todas" else [int(ln[0])]
            bb, ia, _ = cp.preparar(t, pid, pid, anos, anos)
            certo = [None if np.isnan(v := cp._pct(bb, bb.loc[ia], m)) else round(v) for m in ms]
            assert certo == ln[4], (pid, ln[0], certo, ln[4])
    print("  conferidos com a função original:", len(am), "jogadores x 2 recortes, iguais")
    print("comparar:", len(out), "jogadores")
    return sorted(out, key=lambda x: fi.slug(x["n"]))


# ------------------------------------------------------------------------------------------------ parecidos e Artur Jorge
def percentis(b: pd.DataFrame, i, estrito=True) -> list:
    if estrito:                                                        # mesma conta da aba de comparação: empate não conta como superar
        r = b.loc[i]
        return [None if pd.isna(x := r[f"eq_{m}"]) else round(100 * float((REF[r.funcao, m] > x + 1e-9).mean() if m in cp.INVERTIDAS else (REF[r.funcao, m] < x - 1e-9).mean())) for m, *_ in METS]
    return [None if pd.isna(v := b.at[i, f"pa_{m}"]) else round(100 - v if m in cp.INVERTIDAS else v) for m, *_ in METS]


def linha(b, i, parecido, rk, extra=None, estrito=True) -> dict:
    r = b.loc[i]
    return {"n": fi.NOMES.get(int(r.player_id)) or str(r.jogador), "c": clube(r.time), "l": str(r.liga), "pa": PAIS.get(str(r.pais), str(r.pais)), "t": int(r.temporada), "i": None if pd.isna(r.idade_hoje) else int(r.idade_hoje),
            "m": round(r.minutos), "s": round(parecido), "k": rk, "a": int(r.nivel_ajustado), "p": percentis(b, i, estrito), **(extra or {})}


def parecidos(b: pd.DataFrame) -> list[dict]:
    alvo = b[(b.time.astype(str) == "Cruzeiro") & (b.pais == "Brazil") & (b.liga == "Serie A") & (b.temporada == 2026) & (b.minutos >= 900)].sort_values("minutos", ascending=False).drop_duplicates("player_id")
    preco = pd.read_csv(PASTA / "relatorios/gemeos/gerson_ate_10_milhoes.csv", sep=";", decimal=",", encoding="utf-8-sig").set_index("player_id")
    out = []
    for i, r in alvo.iterrows():
        g = gm.buscar_gemeos(b, i, gm.METRICAS, n=30)
        ls = [linha(b, k, x["parecido (%)"], int(x.ranking), {"us": round(float(preco.at[b.at[k, "player_id"], "valor_usd_mi"]), 1), "hoje": str(preco.at[b.at[k, "player_id"], "clube_atual"])}
                    if r.player_id == 30408 and b.at[k, "player_id"] in preco.index else None) for k, x in g.iterrows()]
        out.append({**linha(b, i, 100, 0), "pid": int(r.player_id), "o": str(r.posicao), "x": ls})
    print("parecidos:", [(o["n"], o["x"][0]["n"], o["x"][0]["s"]) for o in out])
    return out


def artur(b: pd.DataFrame) -> dict:
    x = {k: pd.DataFrame(v) for k, v in json.loads((PASTA / "painel/artur_planilha.json").read_text(encoding="utf-8")).items()}
    perfil = x["Perfil do Artur"].replace({"metrica": {"driblado": "foi driblado"}}).set_index("metrica")
    inv = {v: k for k, v in gm.NOMES.items()}; perfil.index = [next(m for n, m in inv.items() if n.lower() == str(i).lower()) for i in perfil.index]
    refs, out = x["Referências"], {}
    for pos in ("Lateral-direito", "Lateral-esquerdo", "Zagueiro"):
        d, ls = x[pos].head(10), []
        for r in d.itertuples():
            q = b[(b.jogador.astype(str) == r.jogador) & (b.time.astype(str) == r.time) & (b.temporada == r.temporada) & (b.liga.astype(str) == r.liga)]
            assert len(q) == 1, (r.jogador, len(q))
            ls.append(linha(b, q.index[0], d.loc[r.Index, "parecido (%)"], int(r.ranking), estrito=False))   # o perfil dele usa a escala do Passo 10
        out[pos] = {"p": [round(100 - perfil.at[m, pos] if m in cp.INVERTIDAS else perfil.at[m, pos]) for m, *_ in METS], "x": ls,
                    "r": [f"{q.jogador} ({clube(q.time)}, {q.temporada})" for q in refs[refs.posicao_ref == pos].itertuples()]}
    return out


def contratacoes(an: list[dict]) -> list[dict]:
    d = pd.read_csv(PASTA / "relatorios/contratacoes_cruzeiro_pedrinho.csv", sep=";", encoding="utf-8-sig")
    apelido = {"Walace Souza": "Walace", "Neyser Villareal": "Néiser Villarreal"}; por = {fi.slug(x["n"]): x for x in an}
    d["x"] = [por.get(fi.slug(apelido.get(n, n))) for n in d["Jogador"]]
    for r in d.itertuples():                                           # jogos, gols e assistências saem das súmulas; o ogol serve de conferência
        if r.x is None:
            print("  sem súmula:", r.Jogador); continue
        ls = [z for j in r.x["j"] for z in j["l"]]; meu = (len(r.x["j"]), sum(z[0] == "g" for z in ls), sum(z[0] == "a" for z in ls))
        i = r.Index; dele = (int(d.at[i, "Jogos total"]), int(d.at[i, "Gols"]), int(d.at[i, "Assistências"]))
        if meu != dele:
            print("  ogol", dele, "súmulas", meu, r.Jogador)
            d.loc[i, ["Jogos total", "Gols", "Assistências"]] = meu
    return [{"n": r["Jogador"], "d": r["Chegada"], "o": r["Posição"], "i": int(r["Idade na chegada"]), "v": r["Veio de"], "t": r["Tipo"], "e": num(r["Valor pago (M €)"], 1), "j": int(r["Jogos total"]), "g": int(r["Gols"]), "a": int(r["Assistências"]),
             "h": r["Clube hoje (ogol)"] if isinstance(r["Clube hoje (ogol)"], str) else ""} for _, r in d.iterrows()]


if __name__ == "__main__":
    import time
    t0 = time.time(); marca = lambda n: print(f"[{time.time() - t0:.0f}s] {n}", flush=True)
    a = analisar(); marca("analisar"); b = gm.carregar_base()
    comp = comparar({x["pid"] for x in a}); marca("comparar"); par = parecidos(b); marca("parecidos"); art = artur(b); marca("artur")
    dados = {"mets": [[n, g, int(m in cp.INVERTIDAS), "%" if m.endswith("_pct") else ""] for m, n, g in METS], "plural": cp.PLURAL, "analisar": a, "comparar": comp, "parecidos": par, "artur": art, "contratacoes": contratacoes(a)}
    f = PASTA / "painel" / "dados.json"; f.write_text(json.dumps(dados, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print({k: len(json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode()) // 1024 for k, v in dados.items()}, "KB")
    for n in ("Kaio Jorge", "Gabriel Barbosa", "Matheus Pereira"):
        j = next(x for x in a if x["n"] == n)["j"]
        print(n, {y: [len(q := [z for z in j if z["a"] == y]), sum(z["t"] for z in q), sum(l[0] == "g" for z in q for l in z["l"]), sum(l[0] == "a" for z in q for l in z["l"]), sum(z["m"] for z in q)] for y in ANOS})
