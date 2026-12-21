"""Camada de ritmo: cada jogador comparado com ele mesmo (princípio RITMA: o sinal está no desvio do próprio ritmo).

Para cada jogador, jogo a jogo do Cruzeiro desde a chegada:
  - jogos de afastamento conhecido (condicoes_adversas.csv com Afastado = sim) saem da conta;
  - ritmo recente = média dos últimos 10 jogos disponíveis (% dos minutos possíveis, % titular, nota);
  - ritmo habitual = média dos jogos disponíveis ANTES desses 10;
  - tendência: minutos dos últimos 10 contra o habitual (15 pontos percentuais ou mais = acima/abaixo do próprio ritmo).
  - curva de adaptação: ritmo nos meses 1-3, 4-6, 7-12 e 13+ depois da chegada.
  - camada qualitativa: condicoes_adversas.csv e observacoes_qualitativas.csv viram faixas no gráfico e texto na planilha.

Entradas: relatorios/contratacoes_cruzeiro_pedrinho.xlsx, dados/brutos/ogol_*.csv, dados/manuais/condicoes_adversas.csv, observacoes_qualitativas.csv
Saídas:   relatorios/ritmo_jogadores.xlsx, ritmo_jogadores.csv e ritmo_jogadores.html (gráficos por jogador)
"""
import json
import sys
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calcular_metricas import PTS, SELECOES        # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
R = PASTA / "relatorios"
JANELA = 10                  # jogos do ritmo recente
LIMIAR_MIN = 0.15            # 15 pontos percentuais de minutos
LIMIAR_NOTA = 0.20
LIM_TIT = 0.60               # titularidade firme: 60% de titular nos últimos 10 jogos disponíveis
LIM_NOTA_BOA = 7.0           # "bons números": nota média do ogol de 7,0 ou mais nos últimos 10 jogos (com 5 ou mais notas)
CURVA = [("Meses 1 a 3", 0, 3), ("Meses 4 a 6", 3, 6), ("Meses 7 a 12", 6, 12), ("Mês 13 em diante", 12, 999)]
ORDEM_VER = {"Sucesso": 0, "Meio-termo": 1, "Fracasso": 2, "Ainda cedo": 3}


def ler_csv_manual(nome):
    d = pd.read_csv(PASTA / "dados" / "manuais" / nome, sep=";", encoding="utf-8-sig")
    for c in ("Início", "Fim"):
        d[c] = d[c].astype("string").where(d[c].notna(), None)
    return d


def pct(x):
    return None if x is None or pd.isna(x) else float(x)


def main():
    ws = openpyxl.load_workbook(R / "contratacoes_cruzeiro_pedrinho.xlsx")["Gestão Pedrinho"]
    cab = [c.value for c in ws[1]]
    lista = pd.DataFrame([[c.value for c in r] for r in ws.iter_rows(min_row=2) if r[0].value], columns=cab)
    lista["Chegada"] = pd.to_datetime(lista["Chegada"])
    todos = pd.read_csv(PASTA / "dados" / "brutos" / "ogol_jogos_todos.csv")
    time_ = pd.read_csv(PASTA / "dados" / "brutos" / "ogol_jogos_cruzeiro.csv")
    cond = ler_csv_manual("condicoes_adversas.csv")
    obsq = ler_csv_manual("observacoes_qualitativas.csv")
    cruz = todos[(todos.equipe == "Cruzeiro") & ~todos.competicao.isin(["S20", "S17", "CSP"])]
    extras = cruz[~cruz.data.isin(time_.data)].drop_duplicates("data")[["data", "adversario", "competicao", "resultado"]]
    jt = pd.concat([time_[["data", "adversario", "competicao", "resultado"]], extras]).drop_duplicates("data").sort_values("data")
    jt["pts"] = jt.resultado.map(PTS)
    tec = pd.read_csv(PASTA / "dados" / "brutos" / "ogol_tecnicos_jogos.csv")[["data", "tecnico"]].drop_duplicates("data")
    jt = jt.merge(tec, on="data", how="left")
    jt["tecnico"] = jt.tecnico.fillna("sem dado")
    fim_geral = jt.data.max()

    resumo, serie, observ, cards = [], [], [], []
    for r in lista.to_dict("records"):
        nome = r["Jogador"]
        ini = r["Chegada"].strftime("%Y-%m-%d")
        meu = cruz[(cruz.jogador == nome) & (cruz.data >= ini)]
        no_clube = r["Clube hoje (ogol)"] == "Cruzeiro"
        fim = fim_geral if no_clube else (meu.data.max() if len(meu) else ini)
        jan = jt[(jt.data >= ini) & (jt.data <= fim)].copy()
        fora = todos[(todos.jogador == nome) & (todos.data >= ini) & (todos.data <= fim) & (todos.equipe != "Cruzeiro")
                     & ~todos.equipe.isin(SELECOES) & ~todos.competicao.isin(["S20", "S17", "CSP"])]
        for _, g_ in fora.groupby("equipe"):
            jan = jan[~((jan.data >= g_.data.min()) & (jan.data <= g_.data.max()))]
        jan = jan.reset_index(drop=True)
        jan["i"] = np.arange(1, len(jan) + 1)
        usados = meu[~meu.nao_utilizado].drop_duplicates("data").set_index("data")
        banco = set(meu[meu.nao_utilizado].data)
        jan["atuou"] = jan.data.isin(usados.index)
        jan["minutos"] = jan.data.map(usados.minutos).fillna(0)
        jan["titular"] = jan.data.map(usados.titular).fillna(False).astype(bool)
        jan["nota"] = jan.data.map(usados.nota)
        jan["gols"] = jan.data.map(usados.gols).fillna(0)
        jan["banco"] = jan.data.isin(banco)
        c_jog = cond[(cond.Jogador == nome) & cond["Início"].notna()]
        af, pr = set(), set()
        marcas = []
        for c_ in c_jog.to_dict("records"):
            ate = c_["Fim"] if isinstance(c_["Fim"], str) else "9999-12-31"
            dentro = jan[(jan.data >= c_["Início"]) & (jan.data <= ate)]
            (af if c_["Afastado"] == "sim" else pr).update(dentro.data)
            if len(dentro):
                marcas.append({"a": int(dentro.i.min()), "b": int(dentro.i.max()), "cl": "af" if c_["Afastado"] == "sim" else "pr",
                               "t": f"{c_['Tipo']}: {c_['Detalhe']}"})
        for o_ in obsq[(obsq.Jogador == nome) & obsq["Início"].notna()].to_dict("records"):
            ate = o_["Fim"] if isinstance(o_["Fim"], str) else "9999-12-31"
            dentro = jan[(jan.data >= o_["Início"]) & (jan.data <= ate)]
            if len(dentro):
                marcas.append({"a": int(dentro.i.min()), "b": int(dentro.i.max()), "cl": "ql", "t": f"{o_['Tipo']}: {o_['Detalhe']}"})
        jan["afastado"] = jan.data.isin(af)
        jan["problema"] = jan.data.isin(pr - af)
        ts = jan[~jan.afastado].copy()
        ts["r_min"] = ts.minutos.rolling(JANELA, min_periods=5).mean() / 90
        ts["r_tit"] = ts.titular.astype(float).rolling(JANELA, min_periods=5).mean()
        ts["r_nota"] = ts.nota.rolling(JANELA, min_periods=3).mean()
        jan = jan.merge(ts[["data", "r_min", "r_tit", "r_nota"]], on="data", how="left")
        n = len(ts)
        # marcos de adaptação, contados desde a data de chegada (ogol)
        ts["r_nn"] = ts.nota.rolling(JANELA, min_periods=1).count()
        def marco(d):
            return None if d is None or pd.isna(d) else (pd.Timestamp(d) - r["Chegada"]).days
        d_est = jan[jan.atuou].data.min() if jan.atuou.any() else None
        d_tit1 = jan[jan.atuou & jan.titular].data.min() if (jan.atuou & jan.titular).any() else None
        firme = ts[ts.r_tit >= LIM_TIT]
        d_firme = firme.data.min() if len(firme) else None
        bons = ts[(ts.r_nota >= LIM_NOTA_BOA) & (ts.r_nn >= 5)]
        d_bons = bons.data.min() if len(bons) else None
        marcos = {"Estreia": marco(d_est), "1º jogo como titular": marco(d_tit1), "Titularidade firme": marco(d_firme), "Nota de 7,0 ou mais": marco(d_bons)}
        i_marco = {k: (int(jan[jan.data == d].i.iloc[0]) if d is not None and not pd.isna(d) else None)
                   for k, d in (("Estreia", d_est), ("1º jogo como titular", d_tit1), ("Titularidade firme", d_firme), ("Nota de 7,0 ou mais", d_bons))}
        meses = (pd.to_datetime(jan.data) - r["Chegada"]).dt.days / 30.4
        # tendência
        rec = ts.tail(JANELA)
        ant = ts.iloc[:-JANELA] if n > JANELA else ts.iloc[0:0]
        prev = ts.iloc[-2 * JANELA:-JANELA] if n >= 2 * JANELA else ts.iloc[0:0]
        m_rec = rec.minutos.mean() / 90 if len(rec) else None
        m_hab = ant.minutos.mean() / 90 if len(ant) >= JANELA else None
        m_prev = prev.minutos.mean() / 90 if len(prev) else None
        t_rec, t_hab = (rec.titular.mean() if len(rec) else None), (ant.titular.mean() if len(ant) >= JANELA else None)
        n_rec, n_hab = rec.nota.mean(), ant.nota.mean() if len(ant) >= JANELA else None
        nn_rec, nn_hab = int(rec.nota.count()), int(ant.nota.count())
        d_min = m_rec - m_hab if m_rec is not None and m_hab is not None else None
        d_nota = n_rec - n_hab if pd.notna(n_rec) and n_hab is not None and pd.notna(n_hab) and nn_rec >= 4 and nn_hab >= 10 else None
        if n < JANELA:
            tend, simb = "Dados insuficientes", "…"
        elif d_min is None:
            tend, simb = "Poucos jogos para comparar (menos de 20)", "…"
        elif d_min >= LIMIAR_MIN:
            tend, simb = "Acima do próprio ritmo", "▲"
        elif d_min <= -LIMIAR_MIN:
            tend, simb = "Abaixo do próprio ritmo", "▼"
        else:
            tend, simb = "No próprio ritmo", "●"
        sinal_nota = "" if d_nota is None else ("nota subindo" if d_nota >= LIMIAR_NOTA else "nota caindo" if d_nota <= -LIMIAR_NOTA else "nota estável")
        # curva de adaptação
        curva = {}
        for nom, a, b in CURVA:
            x = jan[(meses >= a) & (meses < b) & ~jan.afastado]
            curva[nom] = (x.minutos.mean() / 90 if len(x) else None, x.nota.mean() if x.nota.notna().any() else None, len(x))
        atuou_idx = jan[jan.atuou].i
        tit_idx = jan[jan.atuou & jan.titular].i
        # observações em texto
        obs_txt = []
        for c_ in cond[cond.Jogador == nome].to_dict("records"):
            per = f"{c_['Início']} a {c_['Fim'] if isinstance(c_['Fim'], str) else 'em aberto'}" if c_["Início"] else "sem data"
            obs_txt.append(f"[{'afastado' if c_['Afastado'] == 'sim' else 'jogou com o problema'}] {c_['Tipo']} ({per}): {c_['Detalhe']}")
        for o_ in obsq[obsq.Jogador == nome].to_dict("records"):
            per = f"{o_['Início']} a {o_['Fim'] if isinstance(o_['Fim'], str) else 'em aberto'}" if o_["Início"] else "sem data"
            obs_txt.append(f"[{o_['Direção']}] {o_['Tipo']} ({per}): {o_['Detalhe']}")
        for o in obs_txt:
            observ.append({"Jogador": nome, "Observação": o})
        # texto do card
        frases = []
        if m_hab is not None:
            frases.append(f"Últimos {JANELA} jogos disponíveis: {m_rec:.0%} dos minutos, contra {m_hab:.0%} no ritmo habitual ({d_min * 100:+.0f} pontos).")
            if t_hab is not None:
                frases.append(f"Titular em {t_rec:.0%} dos últimos jogos (habitual {t_hab:.0%}).")
            if pd.notna(n_rec) and n_hab is not None and pd.notna(n_hab):
                frases.append(f"Nota {n_rec:.2f} contra {n_hab:.2f} no habitual ({nn_rec} notas recentes).")
        elif n >= 1:
            frases.append(f"Só {n} jogo(s) disponíveis: pouco para falar em ritmo.")
        else:
            frases.append("Nenhum jogo disponível na janela (afastado ou ainda sem jogos).")
        def fmt_m(v):
            return "ainda não" if v is None else (f"{v} dias" if v < 60 else f"{v / 30.4:.1f} meses")
        frases.append(f"Adaptação desde a chegada: estreia {fmt_m(marcos['Estreia'])}, 1º titular {fmt_m(marcos['1º jogo como titular'])}, "
                      f"titularidade firme {fmt_m(marcos['Titularidade firme'])}, nota 7,0 ou mais {fmt_m(marcos['Nota de 7,0 ou mais'])}.")
        if not no_clube:
            frases.append("Hoje fora do clube: a análise vai até a saída.")
        resumo.append({
            "Jogador": nome, "Seu veredito": r["Seu veredito"], "Posição": r["Posição"], "Situação": "No clube" if no_clube else "Saiu do clube",
            "Jogos do time na janela": len(jan), "Jogos disponíveis (sem afastamento)": n,
            "Ritmo recente: % dos minutos": m_rec, "Ritmo habitual: % dos minutos": m_hab, "Diferença (pontos percentuais)": None if d_min is None else d_min * 100,
            "Ritmo dos 10 anteriores: % dos minutos": m_prev,
            "% titular recente": t_rec, "% titular habitual": t_hab,
            "Nota recente": pct(n_rec), "Nota habitual": pct(n_hab), "Diferença de nota": d_nota, "Notas recentes (quantas)": nn_rec,
            "Tendência": tend, "Sinal da nota": sinal_nota,
            **{f"{nom}: % dos minutos": curva[nom][0] for nom, _, _ in CURVA},
            **{f"{nom}: nota": curva[nom][1] for nom, _, _ in CURVA},
            **{f"Dias até {k.lower() if k != 'Estreia' else 'estrear'}": v for k, v in marcos.items()},
            **{f"Meses até {k.lower() if k != 'Estreia' else 'estrear'}": (None if v is None else v / 30.4) for k, v in marcos.items()},
            **{f"Jogo do time em que ocorreu: {k.lower()}": v for k, v in i_marco.items()},
            "Chegada (data do ogol)": r["Chegada"].date(),
            "Jogos do time até estrear": int(atuou_idx.min() - 1) if len(atuou_idx) else None,
            "Jogos do time até o 1º como titular": int(tit_idx.min() - 1) if len(tit_idx) else None,
            "Melhor fase (% dos minutos em 10 jogos)": ts.r_min.max() if len(ts) else None,
            "Pior fase (% dos minutos em 10 jogos)": ts.r_min.min() if len(ts) else None,
            "Observações": " | ".join(obs_txt),
        })
        for g in jan.to_dict("records"):
            serie.append({"Jogador": nome, "Jogo": g["i"], "Data": g["data"], "Adversário": g["adversario"], "Técnico": g["tecnico"], "Resultado": g["resultado"],
                          "Atuou": g["atuou"], "Minutos": g["minutos"], "Titular": g["titular"], "Nota": g["nota"], "Gols": g["gols"],
                          "No banco sem jogar": g["banco"], "Afastamento conhecido": g["afastado"], "Jogou com problema declarado": g["problema"],
                          "Ritmo 10 jogos: % minutos": g["r_min"], "Ritmo 10 jogos: % titular": g["r_tit"], "Ritmo 10 jogos: nota": g["r_nota"]})
        mudancas = []
        for k in range(len(jan)):
            if k == 0 or jan.tecnico[k] != jan.tecnico[k - 1]:
                mudancas.append({"i": int(jan.i[k]), "t": str(jan.tecnico[k])})
        cards.append({
            "nome": nome, "ver": r["Seu veredito"] or "Sem veredito", "pos": r["Posição"], "tend": tend, "simb": simb, "nota_sinal": sinal_nota,
            "texto": " ".join(frases), "n": len(jan), "no_clube": bool(no_clube),
            "dif": None if d_min is None else float(d_min * 100),
            "obs": [o for o in obs_txt],
            "marcas": marcas, "tec": mudancas,
            "s": [{"i": g["i"], "d": g["data"], "adv": g["adversario"], "tec": g["tecnico"], "m": float(g["minutos"]), "t": int(g["titular"]), "a": int(g["atuou"]),
                   "b": int(g["banco"]), "af": int(g["afastado"]), "pr": int(g["problema"]), "nt": pct(g["nota"]),
                   "rm": pct(g["r_min"]), "rn": pct(g["r_nota"])} for g in jan.to_dict("records")],
        })
    df = pd.DataFrame(resumo)
    df["ordem_v"] = df["Seu veredito"].map(ORDEM_VER)
    grupo = adaptacao_por_grupo(df)
    escrever_xlsx(df.drop(columns="ordem_v"), pd.DataFrame(serie), pd.DataFrame(observ), grupo)
    df.drop(columns="ordem_v").to_csv(R / "ritmo_jogadores.csv", sep=";", index=False, encoding="utf-8-sig", decimal=",")
    gerar_html(cards)
    pd.set_option("display.width", 250)
    print(df["Tendência"].value_counts().to_dict())
    print(df[["Jogador", "Seu veredito", "Jogos disponíveis (sem afastamento)", "Ritmo recente: % dos minutos", "Ritmo habitual: % dos minutos",
              "Diferença (pontos percentuais)", "Nota recente", "Nota habitual", "Tendência", "Sinal da nota"]].round(2).to_string(index=False))


def adaptacao_por_grupo(df):
    marcos = [("estrear", "Estreia"), ("1º jogo como titular", "1º titular"), ("titularidade firme", "Titularidade firme"), ("nota de 7,0 ou mais", "Nota 7,0 ou mais")]
    linhas = []
    for ver in ["Sucesso", "Meio-termo", "Fracasso", "Ainda cedo"]:
        x = df[df["Seu veredito"] == ver]
        lin = {"Grupo": ver, "Jogadores": len(x), "Meses de clube (mediana)": ((pd.Timestamp("2026-12-17") - pd.to_datetime(x["Chegada (data do ogol)"])).dt.days / 30.4).median()}
        for col, nome in marcos:
            m = x[f"Meses até {col}"]
            lin[f"{nome}: % que chegou"] = m.notna().mean()
            lin[f"{nome}: meses (mediana de quem chegou)"] = m.median()
        linhas.append(lin)
    return pd.DataFrame(linhas)


def escrever_xlsx(res, serie, observ, grupo):
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    leia = pd.DataFrame({"Leia primeiro": [
        "Camada de ritmo: cada jogador comparado com ele mesmo (princípio RITMA: o sinal está no desvio do próprio ritmo, não na média geral). Dados do ogol.com.br em 17/12/2026.",
        f"Ritmo recente = média dos últimos {JANELA} jogos disponíveis do Cruzeiro. Ritmo habitual = média dos jogos disponíveis antes desses {JANELA}. 'Disponível' = fora dos períodos de afastamento conhecido (condicoes_adversas.csv com Afastado = sim).",
        f"Tendência: Acima ou Abaixo do próprio ritmo quando o % de minutos recente difere do habitual em {int(LIMIAR_MIN * 100)} pontos percentuais ou mais. Com menos de 20 jogos disponíveis não há habitual e a tendência fica como 'Poucos jogos'. O limiar é provisório.",
        f"Sinal da nota: nota recente contra a habitual, só com 4 ou mais notas recentes e 10 ou mais habituais; diferença de {LIMIAR_NOTA:.2f} ou mais. A nota do ogol varia pouco (6,5 a 7,2), então ela é complemento dos minutos.",
        "Curva de adaptação: % dos minutos e nota nos meses 1 a 3, 4 a 6, 7 a 12 e 13 em diante depois da chegada (jogos disponíveis).",
        "Tempo de adaptação (marcos desde a data de chegada do ogol): estreia, 1º jogo como titular, titularidade firme (60% de titular nos últimos 10 jogos disponíveis) e nota de 7,0 ou mais (média de 10 jogos, com 5 ou mais notas). Os limiares são provisórios. A data de chegada vem do ogol e pode diferir da data de assinatura (lista Para conferir).",
        "Camada qualitativa: condicoes_adversas.csv e observacoes_qualitativas.csv. Aparecem como faixas no gráfico (ritmo_jogadores.html) e na aba Observações. Quem sai do clube é analisado até a saída.",
        "Limites: poucos jogos geram ruído; minutos dependem do técnico e do esquema, não só do jogador; o ogol não traz assistências por jogo nem lesões datadas. Saúde mental e questões pessoais entram só como categoria geral.",
    ]})
    caminho = R / "ritmo_jogadores.xlsx"
    cab = PatternFill("solid", fgColor="1F3B6E")
    with pd.ExcelWriter(caminho, engine="openpyxl") as xw:
        leia.to_excel(xw, sheet_name="Leia primeiro", index=False)
        res.to_excel(xw, sheet_name="Resumo", index=False)
        serie.to_excel(xw, sheet_name="Série por jogo", index=False)
        grupo.to_excel(xw, sheet_name="Adaptação por grupo", index=False)
        observ.to_excel(xw, sheet_name="Observações", index=False)
        wb = xw.book
        for ws in wb.worksheets:
            if ws.title == "Leia primeiro":
                ws.column_dimensions["A"].width = 150
                for row in ws.iter_rows(min_row=2):
                    row[0].alignment = Alignment(wrap_text=True, vertical="top")
                continue
            for i, c in enumerate(ws[1], 1):
                c.font = Font(bold=True, color="FFFFFF")
                c.fill = cab
                c.alignment = Alignment(wrap_text=True, vertical="center")
                ws.column_dimensions[get_column_letter(i)].width = 20 if i == 1 else 14
                if str(c.value).startswith("%") or "% dos minutos" in str(c.value) or "% titular" in str(c.value) or "% minutos" in str(c.value):
                    for cel in ws[get_column_letter(i)][1:]:
                        cel.number_format = "0%"
            ws.row_dimensions[1].height = 62
            ws.freeze_panes = "B2"
        wb["Resumo"].column_dimensions["Z"].width = 28
        wb["Observações"].column_dimensions["B"].width = 140
        ws = wb["Resumo"]
        for i, c in enumerate(ws[1], 1):
            if c.value in ("Observações", "Tendência"):
                ws.column_dimensions[get_column_letter(i)].width = 80 if c.value == "Observações" else 30


def gerar_html(cards):
    modelo = (PASTA / "scripts" / "modelo_ritmo.html").read_text(encoding="utf-8")
    dados = json.dumps(cards, ensure_ascii=False, separators=(",", ":"))
    (R / "ritmo_jogadores.html").write_text(modelo.replace("__DADOS__", dados), encoding="utf-8")


if __name__ == "__main__":
    main()
