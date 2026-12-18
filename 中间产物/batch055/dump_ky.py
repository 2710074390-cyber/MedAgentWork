# -*- coding: utf-8 -*-
"""按 source_id 打印考研题完整信息，便于人工编写 spec。"""
import json, sys

rows = {r["source_id"]: r for r in (json.loads(l) for l in open(
    r"C:\Users\38063\Desktop\MedAgentWork\question_bank\real_questions\kaoyan_items.jsonl", encoding="utf-8"))}
for sid in sys.argv[1:]:
    r = rows.get(sid)
    if not r:
        print("NOT FOUND", sid); continue
    print("=" * 60)
    print(sid, r["year"], r["question_type"], "ans=", r["answer"], "conf=", r.get("answer_confidence"))
    print("STEM:", r["stem"])
    for i, o in enumerate(r["options"]):
        print(f"  {'ABCDE'[i]}. {o}")
    print("EXP:", r["explanation"])