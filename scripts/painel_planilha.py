"""Passa as abas do Excel dos gêmeos para JSON (o ambiente machine_learning não lê Excel). Uso: python scripts/painel_planilha.py"""
import json
from pathlib import Path

import pandas as pd

P = Path(__file__).resolve().parents[1]
x = pd.ExcelFile(P / "relatorios/gemeos_cruzeiro.xlsx")
out = {"Perfil do Artur": x.parse("Perfil do Artur").rename(columns=lambda c: "metrica" if str(c).startswith("Unnamed") else c)}
out |= {s: x.parse(s) for s in ("Referências", "Padrão por posição", "Lateral-direito", "Lateral-esquerdo", "Zagueiro")}
(P / "painel").mkdir(exist_ok=True)
(P / "painel/artur_planilha.json").write_text(json.dumps({k: json.loads(v.to_json(orient="records", force_ascii=False)) for k, v in out.items()}, ensure_ascii=False), encoding="utf-8")
