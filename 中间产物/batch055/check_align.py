# -*- coding: utf-8 -*-
"""核对 shuffle 后：explanation 的「A：…」行 与 per_option.why 是否逐字一致（同标签）。"""
import json, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
items = json.load(open(ROOT / "中间产物/batch055/ALL_questions.json", encoding="utf-8"))
bad, ok = [], 0
for q in items:
    if q["type"] == "判断":
        continue
    lines = {m.group(1): m.group(2).strip() for m in re.finditer(r"^([A-E])：(.+)$", q["explanation"], re.M)}
    per = {p["label"]: (p.get("why") or "").strip() for p in q["learning_value"]["per_option"]}
    for lab, why in per.items():
        if lab not in lines:
            bad.append((q["id"], lab, "expl 缺行"))
        elif lines[lab].rstrip("。") != why.rstrip("。"):
            bad.append((q["id"], lab, why[:20], lines[lab][:20]))
        else:
            ok += 1
print(f"逐字对位 {ok} 处｜不一致 {len(bad)} 处")
for x in bad[:10]:
    print("  ", x)