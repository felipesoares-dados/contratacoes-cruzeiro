"""Retorno financeiro de cada contratação (valor pago x valor de mercado x venda), com os dados do ogol.

Entradas: relatorios/contratacoes_cruzeiro_pedrinho.csv, dados/brutos/ogol_valor_mercado.csv, dados/brutos/ogol_transferencias_jogador.csv
Saída:    relatorios/valor_e_vendas.csv

Regras:
- valor na chegada = primeiro valor de mercado registrado com a equipe Cruzeiro (ou, se não houver, o último antes da chegada);
- valor atual no Cruzeiro = último valor registrado com a equipe Cruzeiro; pico = maior valor registrado no Cruzeiro;
- venda definitiva = linha "Definitivo" da coluna "Saída registrada" da lista; o preço vem da transferência do Cruzeiro (ogol id 2236) para outro clube;
- resultado realizado = preço de venda − valor pago. Sem venda: resultado a valor de mercado = último valor no Cruzeiro − valor pago (não realizado);
- livres e empréstimos de entrada: valor pago = 0 e o salário não é conhecido, então o resultado é só a variação do valor de mercado.
Limites: o valor de mercado do ogol é estimativa; a lista de vendas pode estar incompleta; salários e luvas não entram.
"""
from pathlib import Path

import pandas as pd

PASTA = Path(__file__).resolve().parent.parent
CRUZEIRO_ID = 2236


def main():
    lista = pd.read_csv(PASTA / "relatorios" / "contratacoes_cruzeiro_pedrinho.csv", sep=";", decimal=",")
    merc = pd.read_csv(PASTA / "dados" / "brutos" / "ogol_valor_mercado.csv")
    trf = pd.read_csv(PASTA / "dados" / "brutos" / "ogol_transferencias_jogador.csv")
    merc["data"] = pd.to_datetime(merc.data)
    trf["data"] = pd.to_datetime(trf.data)
    linhas = []
    for r in lista.to_dict("records"):
        n = r["Jogador"]
        cheg = pd.to_datetime(r["Chegada"])
        m = merc[merc.jogador == n].sort_values("data")
        mc = m[(m.equipe == "Cruzeiro") & (m.data >= cheg - pd.Timedelta(days=30))]   # ignora passagens antigas pelo clube
        antes = m[m.data <= cheg]
        v_cheg = mc.valor_eur.iloc[0] / 1e6 if len(mc) else (antes.valor_eur.iloc[-1] / 1e6 if len(antes) else None)
        d_cheg = mc.data.iloc[0].date() if len(mc) else None
        v_atual = mc.valor_eur.iloc[-1] / 1e6 if len(mc) else None
        v_outro = m.valor_eur.iloc[-1] / 1e6 if len(m) else None        # último valor, em qualquer clube
        usa_outro = v_atual is None and v_outro is not None
        if usa_outro:
            v_atual = v_outro
        d_atual = mc.data.iloc[-1].date() if len(mc) else None
        pico = mc.valor_eur.max() / 1e6 if len(mc) else None
        pago = r["Valor pago (M €)"]
        pago = float(pago) if pd.notna(pago) else None
        saida = str(r["Saída registrada"]) if pd.notna(r["Saída registrada"]) else ""
        definitiva = "Definitivo" in saida and "Sem equipe" not in saida
        venda = None
        if definitiva:
            s = trf[(trf.jogador == n) & (trf.equipe_origem_id == CRUZEIRO_ID) & (trf.data > cheg) & (trf.valor_eur > 0)]
            venda = s.valor_eur.iloc[-1] / 1e6 if len(s) else None
        tipo = r["Tipo"]
        if definitiva and venda is not None and pago is not None:
            situ, res = "Vendido", venda - pago
        elif definitiva and venda is not None:
            situ, res = "Vendido", venda - 0.0
        elif definitiva:
            situ, res = "Saiu sem valor registrado", None
        elif r["Clube hoje (ogol)"] != "Cruzeiro" and not saida:
            situ, res = "Saiu (saída não registrada no ogol)", None
        elif r["Clube hoje (ogol)"] != "Cruzeiro" and "Empréstimo" in saida:
            situ, res = "Emprestado a outro clube", (v_atual - pago) if (v_atual is not None and pago is not None) else None
        elif tipo == "Empréstimo":
            situ, res = "Emprestado ao Cruzeiro", None
        else:
            situ = "No clube"
            res = (v_atual - (pago or 0.0)) if v_atual is not None else None
        linhas.append({
            "Jogador": n, "Tipo": tipo, "Chegada": cheg.date(), "Situação": situ,
            "Valor pago (M €)": pago, "Valor de mercado na chegada (M €)": v_cheg, "Data desse valor": d_cheg,
            "Pago ÷ valor de mercado na chegada": (pago / v_cheg) if (pago is not None and v_cheg) else None,
            "Último valor no Cruzeiro (M €)": None if usa_outro else v_atual,
            "Último valor, qualquer clube (M €)": v_outro, "Data do último valor": d_atual, "Pico no Cruzeiro (M €)": pico,
            "Valorização no Cruzeiro (%)": (v_atual / v_cheg - 1) if (v_atual is not None and v_cheg) else None,
            "Preço de venda (M €)": venda,
            "Resultado (M €)": res,
            "Tipo de resultado": ("Realizado (venda − pago)" if situ == "Vendido"
                                  else ("Não realizado (valor de mercado de outro clube − pago)" if usa_outro else "Não realizado (valor de mercado − pago)") if res is not None
                                  else "Sem como calcular"),
        })
    df = pd.DataFrame(linhas)
    df.to_csv(PASTA / "relatorios" / "valor_e_vendas.csv", sep=";", index=False, encoding="utf-8-sig", decimal=",")
    pd.set_option("display.width", 250)
    print(df[["Jogador", "Tipo", "Situação", "Valor pago (M €)", "Valor de mercado na chegada (M €)", "Último valor no Cruzeiro (M €)",
              "Pico no Cruzeiro (M €)", "Preço de venda (M €)", "Resultado (M €)"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
