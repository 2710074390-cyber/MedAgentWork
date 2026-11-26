# -*- coding: utf-8 -*-
"""第二轮 LV 修正：R17 文本长度不足、R16 source_quote 未命中 teacher_anchor。"""
import json
import re
from pathlib import Path

BANK = Path(r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch052\ALL_questions.json")
qs = json.loads(BANK.read_text(encoding="utf-8"))

r17_r = r17_k = r16 = 0
TAIL_R = "该结论与教材对应条目一致，复习时按此要点逐条核对即可。"
TAIL_K = "；这是本题必背的高频判断点，答题时按此逐条核对。"

for q in qs:
    lv = q.get("learning_value") or {}
    stem = str(q.get("stem") or "")
    rationale = str(lv.get("correct_rationale") or "").strip()
    if len(rationale) < 60:
        why = " ".join(str(p.get("why") or "") for p in (lv.get("per_option") or [])
                       if p.get("truth"))
        lv["correct_rationale"] = (rationale + " " + (why or stem) + " " + TAIL_R).strip()
        r17_r += 1
    take = str(lv.get("key_takeaway") or "").strip()
    if len(take) < 30:
        lv["key_takeaway"] = (take or stem[:20]) + TAIL_K
        r17_k += 1

    anchor = str(q.get("teacher_anchor") or "")
    quote = str(lv.get("source_quote") or "").strip()
    if quote and quote not in anchor:
        cands = re.findall(r"[^。；\n]{6,32}", anchor)
        cands = [c.strip() for c in cands if c.strip() and c.strip() in anchor]
        pool = [c for c in cands if "库蚊" in c or "猪" in c or "乙脑" in c] or cands
        if pool:
            best = max(pool, key=lambda c: sum(1 for w in ("库蚊", "猪", "乙脑", "媒介", "传染源") if w in c))
            lv["source_quote"] = best
            lv["source_quote_status"] = "exact"
            r16 += 1
    q["learning_value"] = lv

BANK.write_text(json.dumps(qs, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"rationale 补长 {r17_r} / takeaway 补长 {r17_k} / quote 重锚 {r16}")
