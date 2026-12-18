# -*- coding: utf-8 -*-
"""把 4 道 A2 的第二概念 role 从 related 改为 differential（消除 HC-27 WARN）。"""
import json
from pathlib import Path

p = Path(r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch052\ALL_questions.json")
qs = json.loads(p.read_text(encoding="utf-8"))
TARGET = {"batch052-Q045", "batch052-Q056", "batch052-Q057", "batch052-Q228"}
n = 0
for q in qs:
    if q["id"] in TARGET:
        for c in q.get("concepts", []):
            if c.get("role") == "related":
                c["role"] = "differential"
                n += 1
p.write_text(json.dumps(qs, ensure_ascii=False, indent=2), encoding="utf-8")
print("role -> differential:", n)
