# -*- coding: utf-8 -*-
"""筛选能通过选项规则（R2/R10/R11）的考研原题，供选题使用。"""
import json, sys
sys.path.insert(0, r"C:\Users\38063\Desktop\MedAgentWork")
from scripts.validate.rules_numeric import check_r2_length_ratio
from scripts.validate.rules_structural import check_r10_clue_repetition, check_r11_convergence, check_r13_length_ceiling

rows = [json.loads(l) for l in open(r"C:\Users\38063\Desktop\MedAgentWork\question_bank\real_questions\kaoyan_items.jsonl", encoding="utf-8")]
mode = sys.argv[1] if len(sys.argv) > 1 else "A"
out = []
for r in rows:
    if r.get("subject") != "外科学" and "外科学" not in (r.get("subject_aliases") or []):
        continue
    t = r["question_type"]
    if mode == "A" and not (t in ("A1", "A2") and len(r["options"]) == 5 and len(str(r.get("answer", ""))) == 1):
        continue
    if mode == "X" and not (t == "X" and len(r["options"]) in (4, 5)):
        continue
    q = {
        "id": r["source_id"], "type": "X" if t == "X" else "A1",
        "question": r["stem"], "stem": r["stem"], "answer": r["answer"],
        "options": {("ABCDE"[i]): o for i, o in enumerate(r["options"])},
    }
    fails = []
    for fn in (check_r2_length_ratio, check_r10_clue_repetition, check_r11_convergence, check_r13_length_ceiling):
        for iss in fn(q):
            if iss.get("severity") == "FAIL":
                fails.append(iss["rule"] + ":" + iss["detail"][:40])
    if not fails:
        out.append((r["source_id"], r["year"], t, r["answer"], r["stem"][:60]))
print(f"pass={len(out)}")
for x in out:
    print("|".join(str(i) for i in x))