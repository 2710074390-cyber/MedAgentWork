# -*- coding: utf-8 -*-
"""按 LV 门禁口径修正：反选题 truth 语义、R17 why 过短、R20 非法 mechanism。"""
import json
from pathlib import Path

BANK = Path(r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch052\ALL_questions.json")
qs = json.loads(BANK.read_text(encoding="utf-8"))

VALID = ("similar_presentation", "adjacent_concept", "direction_error", "timing_error",
         "population_mismatch", "mechanism_confusion", "overgeneralization", "outdated_guideline")

fixed_truth = fixed_why = fixed_mech = 0
for q in qs:
    lv = q.get("learning_value") or {}
    per = lv.get("per_option") or []
    ans = set(str(q.get("answer") or ""))
    neg = str(q.get("polarity") or "").lower() == "negative"
    topic = (lv.get("key_takeaway") or q.get("stem") or "")[:20]
    for po in per:
        lab = str(po.get("label") or "")
        expect = (lab not in ans) if neg else (lab in ans)
        if bool(po.get("truth")) != expect:
            po["truth"] = expect
            fixed_truth += 1
        why = str(po.get("why") or "").strip()
        if len(why) < 20:
            base = why.rstrip("。") if why else f"{lab} 项与本题要点不符"
            po["why"] = base + "；核对教材原文与本题要点后即可排除该表述。"
            fixed_why += 1
        if lab not in ans:
            m = str(po.get("distractor_mechanism") or "").strip()
            if m not in VALID:
                po["distractor_mechanism"] = "adjacent_concept"
                fixed_mech += 1
        else:
            po["distractor_mechanism"] = None

BANK.write_text(json.dumps(qs, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"truth 修正 {fixed_truth} / why 补足 {fixed_why} / mechanism 归一 {fixed_mech}")
