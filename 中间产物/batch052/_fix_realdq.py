# -*- coding: utf-8 -*-
"""为真题来源题补 answer_confidence（取自 origin），修复 GATE-REALQ low_answer_confidence。"""
import json
from pathlib import Path

p = Path(r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch052\ALL_questions.json")
qs = json.loads(p.read_text(encoding="utf-8"))
n = 0
for q in qs:
    for key in ("kaoyan_origin", "zhiyi_pdf_origin", "zhiyi_origin"):
        o = q.get(key)
        if isinstance(o, dict):
            conf = o.get("answer_confidence")
            if conf:
                q["answer_confidence"] = conf
            if o.get("license") and not q.get("license"):
                q["license"] = o["license"]
            n += 1
            break
p.write_text(json.dumps(qs, ensure_ascii=False, indent=2), encoding="utf-8")
print("real-origin items patched:", n)
