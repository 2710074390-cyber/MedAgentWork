# -*- coding: utf-8 -*-
"""给 4 道 A2 补第二概念（HC-27 要求 A2+ ≥2 概念）。"""
import json
import re
from pathlib import Path

BANK = Path(r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch052\ALL_questions.json")
qs = json.loads(BANK.read_text(encoding="utf-8"))
by = {q["id"]: q for q in qs}

SECOND = {
    "batch052-Q045": ("抗病毒药物选择", ["恩替卡韦", "替诺福韦", "抗病毒"]),
    "batch052-Q056": ("甲肝粪-口传播", ["粪-口", "粪口", "消化道"]),
    "batch052-Q057": ("抗-HBs保护性", ["抗-HBs", "保护性"]),
    "batch052-Q228": ("血吸虫病原治疗", ["吡喹酮"]),
}

for qid, (title, keys) in SECOND.items():
    q = by[qid]
    anchor = str(q.get("teacher_anchor") or "")
    lv = q.get("learning_value") or {}
    quote = str(lv.get("source_quote") or "")
    ev = ""
    for k in keys:
        idx = anchor.find(k)
        if idx != -1:
            ev = anchor[max(0, idx - 20):idx + 40].strip()
            break
    if not ev:
        ev = (quote or str(lv.get("answer_evidence") or ""))[:80]
    q.setdefault("concepts", []).append({
        "role": "secondary",
        "keypoint": (q.get("keypoint_ref") or ["第1条"])[0],
        "title": title,
        "evidence": ev,
    })

BANK.write_text(json.dumps(qs, ensure_ascii=False, indent=2), encoding="utf-8")
print("concepts patched:", list(SECOND))
