"""Monta a lista de contratações do Cruzeiro na gestão do Pedro Lourenço (Pedrinho) e grava a planilha de avaliação.

Entradas (dados/brutos, vindas do ogol.com.br em 17/12/2026):
    ogol_transferencias_cruzeiro_2024_2026.csv   entradas e saídas por temporada
    ogol_jogadores_perfil.csv                    posição, nascimento, carreira (jogos, gols, assistências por temporada)

Saída: relatorios/contratacoes_cruzeiro_pedrinho.xlsx e .csv

Escolhas (mudam se o Felipe decidir outra coisa):
    - Gestão do Pedrinho = a partir de 29/04/2024 (compra de 90% da SAF). Antes disso vai para a aba "Referência".
    - Um jogador por linha, mesmo que tenha chegado por empréstimo e sido comprado depois (aparece em "Efetivação").
    - Não entram: retornos de empréstimo e quem veio da própria base (aba "Fora da lista").
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

PASTA = Path(__file__).resolve().parents[1]
BRUTOS = PASTA / "dados" / "brutos"
SAIDA = PASTA / "relatorios"
INICIO_GESTAO = pd.Timestamp("2024-04-29")

POSICOES = ["Goleiro", "Zagueiro", "Lateral Direito", "Lateral Esquerdo", "Volante", "Meia Central", "Meia Ofensivo",
            "Ponta Direita", "Ponta Esquerda", "Centroavante", "2º Atacante"]
GRUPO = {"Goleiro": "Goleiro", "Zagueiro": "Defensor", "Lateral Direito": "Defensor", "Lateral Esquerdo": "Defensor",
         "Volante": "Meio-campista", "Meia Central": "Meio-campista", "Meia Ofensivo": "Meio-campista",
         "Ponta Direita": "Atacante", "Ponta Esquerda": "Atacante", "Centroavante": "Atacante", "2º Atacante": "Atacante"}
PARA_BASE = {"https://www.ogol.com.br/jogador/jose/1046507"}   # José (hoje Janderson): veio do Fluminense-PI para o sub-20
CRUZEIRO_JOGOU = re.compile(r"^Cruzeiro(?: \(E\) \[(?!S\d+\]|B\])[^\]]+\])?$")   # exclui sub-20, time B e "emprestado a outro"


def valor_eur(txt: str) -> float | None:
    m = re.match(r"^([\d.,]+) (M|mil) €$", txt.strip())
    if not m:
        return None
    n = float(m[1].replace(",", "."))
    return n * (1e6 if m[2] == "M" else 1e3)


def janela(d: pd.Timestamp) -> str:
    if d.month >= 10:
        return f"início de {d.year + 1}"
    return f"início de {d.year}" if d.month <= 4 else f"meio de {d.year}"


def posicoes(txt: str) -> list[str]:
    achou = sorted(((txt.find(p), p) for p in POSICOES if p in txt))
    return [p for _, p in achou]


def carreira_cruzeiro(txt: str) -> dict[int, tuple[int, int, int]]:
    """'2024:Cruzeiro:24:3:0;Sassuolo:32:2:3;...' -> {2024: (jogos, gols, assistências)} só do Cruzeiro profissional."""
    por_ano: dict[int, list[int]] = {}
    ano = None
    for item in txt.split(";"):
        partes = item.split(":")
        if re.fullmatch(r"\d{4}(/\d{2})?", partes[0]):
            ano = partes[0]
            partes = partes[1:]
        if len(partes) < 4 or not ano or "/" in ano:
            continue
        time, j, g, a = partes[0], partes[1], partes[2], partes[3]
        if CRUZEIRO_JOGOU.match(time):
            v = por_ano.setdefault(int(ano), [0, 0, 0])
            for i, x in enumerate((j, g, a)):
                v[i] += int(x) if x.isdigit() else 0
    return {k: tuple(v) for k, v in por_ano.items()}


def clube_atual(titulo: str) -> str:
    partes = [p.strip() for p in titulo.split(" - ")]
    if len(partes) >= 3 and not partes[1].startswith("Informa"):
        return partes[1]
    return "sem clube"


def main():
    tr = pd.read_csv(BRUTOS / "ogol_transferencias_cruzeiro_2024_2026.csv")
    pf = pd.read_csv(BRUTOS / "ogol_jogadores_perfil.csv").fillna("")
    perfil = {r.link: r for r in pf.itertuples()}
    tr["data"] = pd.to_datetime(tr.data, errors="coerce")
    entradas = tr[tr.sentido == "entrada"].copy()
    saidas = tr[tr.sentido == "saida"].copy()

    fora = entradas[(entradas.tipo == "Volta de Empréstimo") | (entradas.outro_clube == "Cruzeiro")]
    entradas = entradas.drop(fora.index)
    # Contratados que o Felipe mandou tratar como base (17/12/2026): saem desta lista e vão para o segundo modelo.
    para_base = entradas[entradas.link.isin(PARA_BASE)]
    entradas = entradas.drop(para_base.index)

    linhas = []
    for link, g in entradas.groupby("link"):
        g = g.sort_values("data")
        p = perfil[link]
        primeira = g.iloc[0]
        efet = g[(g.tipo == "Definitivo")].iloc[1:] if primeira.tipo == "Definitivo" else g[(g.tipo == "Definitivo")]
        tipo_inicial = primeira.tipo
        v_ini = valor_eur(primeira.valor)
        if tipo_inicial == "Definitivo":
            tipo = "Livre" if primeira.valor == "Custo zero" else "Compra"
        else:
            tipo = "Empréstimo"
        efetivacao = ""
        if tipo_inicial == "Empréstimo" and len(efet):
            e = efet.iloc[0]
            efetivacao = f"{e.data:%d/%m/%Y}" + (f" · {valor_eur(e.valor) / 1e6:.2f} M €" if valor_eur(e.valor) else "")
        pos = posicoes(p.posicao)
        nasc = pd.Timestamp(p.nascimento[:10])
        idade = (primeira.data - nasc).days / 365.25
        carr = carreira_cruzeiro(p.carreira)
        desde = primeira.data.year
        carr = {a: v for a, v in carr.items() if a >= desde}
        s = saidas[(saidas.link == link) & (saidas.data >= primeira.data)].sort_values("data")
        saida = " | ".join(f"{r.outro_clube} · {r.tipo}" + (f" · {valor_eur(r.valor) / 1e6:.2f} M €" if valor_eur(r.valor) else "")
                           + f" · {r.data:%d/%m/%Y}" for r in s.itertuples())
        linhas.append({
            "Chegada": primeira.data, "Janela": janela(primeira.data), "Jogador": primeira.jogador,
            "Posição": pos[0] if pos else p.posicao, "Outras posições": ", ".join(pos[1:]),
            "Grupo": GRUPO.get(pos[0], "") if pos else "", "Idade na chegada": round(idade, 1),
            "Nacionalidade": re.sub(r"(?<=[a-zçãéíóú])(?=[A-Z])", "/", p.nacionalidade.replace("/ Dupla Nacionalidade", "")),
            "Veio de": primeira.outro_clube, "Tipo": tipo,
            "Valor pago (M €)": round(v_ini / 1e6, 2) if v_ini else None, "Efetivação": efetivacao,
            "Clube hoje (ogol)": clube_atual(p.titulo), "Saída registrada": saida,
            "Jogos 2024": carr.get(2024, (0, 0, 0))[0], "Jogos 2025": carr.get(2025, (0, 0, 0))[0],
            "Jogos 2026": carr.get(2026, (0, 0, 0))[0],
            "Jogos total": sum(v[0] for v in carr.values()), "Gols": sum(v[1] for v in carr.values()),
            "Assistências": sum(v[2] for v in carr.values()),
            "Seu veredito": "", "Sua observação": "", "ogol": link,
        })
    df = pd.DataFrame(linhas).sort_values(["Chegada", "Jogador"]).reset_index(drop=True)
    df.insert(0, "Nº", range(1, len(df) + 1))
    gestao = df[df.Chegada >= INICIO_GESTAO].reset_index(drop=True)
    gestao["Nº"] = range(1, len(gestao) + 1)
    ref = df[df.Chegada < INICIO_GESTAO].reset_index(drop=True)
    ref["Nº"] = range(1, len(ref) + 1)

    fora_lista = pd.concat([
        fora[["data", "jogador", "outro_clube", "tipo", "valor", "link"]].assign(motivo=lambda x: x.tipo.map(
            lambda t: "retorno de empréstimo" if t == "Volta de Empréstimo" else "veio da base")),
        para_base[["data", "jogador", "outro_clube", "tipo", "valor", "link"]].assign(
            motivo="contratado para a base (vai para o segundo modelo)"),
    ]).rename(columns={"data": "Data", "jogador": "Jogador", "outro_clube": "Clube de origem", "tipo": "Tipo", "valor": "Valor",
                       "link": "ogol", "motivo": "Por que ficou de fora"}).sort_values("Data")
    fora_lista["Data"] = fora_lista.Data.dt.strftime("%d/%m/%Y")
    out_saidas = saidas.sort_values("data").assign(Data=lambda x: x.data.dt.strftime("%d/%m/%Y")).rename(columns={
        "jogador": "Jogador", "outro_clube": "Destino", "tipo": "Tipo", "valor": "Valor", "link": "ogol"})[
        ["Data", "Jogador", "Destino", "Tipo", "Valor", "ogol"]]

    SAIDA.mkdir(exist_ok=True)
    g_csv = gestao.copy()
    g_csv["Chegada"] = g_csv.Chegada.dt.strftime("%Y-%m-%d")
    g_csv.to_csv(SAIDA / "contratacoes_cruzeiro_pedrinho.csv", index=False, encoding="utf-8-sig", sep=";")

    caminho = SAIDA / "contratacoes_cruzeiro_pedrinho.xlsx"
    with pd.ExcelWriter(caminho, engine="openpyxl", datetime_format="DD/MM/YYYY") as xw:
        gestao.to_excel(xw, sheet_name="Gestão Pedrinho", index=False)
        ref.to_excel(xw, sheet_name="Referência (antes de 29-04-24)", index=False)
        fora_lista.to_excel(xw, sheet_name="Fora da lista", index=False)
        out_saidas.to_excel(xw, sheet_name="Saídas (ogol)", index=False)
        leia = pd.DataFrame({"Leia primeiro": [
            "Lista de contratações do Cruzeiro desde 29/04/2024 (Pedro Lourenço assumiu a SAF). Fonte: ogol.com.br, 17/12/2026.",
            "Preencha 'Seu veredito' (lista suspensa) e, se quiser, 'Sua observação'. Nada foi julgado por mim.",
            "Jogos, gols e assistências: todas as competições, só pelo Cruzeiro profissional, desde a chegada. Temporada 2026 pode estar completa ou parcial.",
            "Valor pago: o que o ogol registra (estimativa, não é número oficial). 'Livre' = custo zero. Vazio = não divulgado.",
            "Aba 'Referência': chegadas de dez/2023 a 28/04/2024, ainda na gestão do Ronaldo (o Pedro já era sócio com 20%).",
            "Aba 'Fora da lista': retornos de empréstimo e jogadores da base, que não são contratação.",
        ]})
        leia.to_excel(xw, sheet_name="Leia primeiro", index=False)

        wb = xw.book
        wb.move_sheet("Leia primeiro", offset=-4)
        cab = PatternFill("solid", fgColor="1F3864")
        usuario = PatternFill("solid", fgColor="FFF2CC")
        for ws in wb.worksheets:
            for c in ws[1]:
                c.font = Font(bold=True, color="FFFFFF")
                c.fill = cab
                c.alignment = Alignment(wrap_text=True, vertical="center")
            ws.freeze_panes = "E2" if ws.title.startswith(("Gestão", "Referência")) else "A2"
            for i, col in enumerate(ws.columns, 1):
                tam = max(len(str(c.value)) if c.value is not None else 0 for c in col)
                ws.column_dimensions[get_column_letter(i)].width = min(max(10, tam + 2), 60)
        ws = wb["Leia primeiro"]
        ws.column_dimensions["A"].width = 140
        for ws in (wb["Gestão Pedrinho"], wb["Referência (antes de 29-04-24)"]):
            cols = {c.value: c.column_letter for c in ws[1]}
            dv = DataValidation(type="list", formula1='"Sucesso,Meio-termo,Fracasso,Ainda cedo"', allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{cols['Seu veredito']}2:{cols['Seu veredito']}{ws.max_row}")
            for nome in ("Seu veredito", "Sua observação"):
                ws[f"{cols[nome]}1"].fill = PatternFill("solid", fgColor="BF8F00")
                for r in range(2, ws.max_row + 1):
                    ws[f"{cols[nome]}{r}"].fill = usuario
            ws.column_dimensions[cols["Sua observação"]].width = 40
            ws.column_dimensions[cols["Saída registrada"]].width = 50
            for r in range(2, ws.max_row + 1):
                ws[f"{cols['Chegada']}{r}"].number_format = "DD/MM/YYYY"

    print("na gestão:", len(gestao), "| referência:", len(ref), "| fora da lista:", len(fora_lista), "| saídas:", len(out_saidas))
    print(gestao.groupby("Janela").size().to_string())
    print(gestao.Tipo.value_counts().to_dict(), gestao.Grupo.value_counts().to_dict())


if __name__ == "__main__":
    main()
