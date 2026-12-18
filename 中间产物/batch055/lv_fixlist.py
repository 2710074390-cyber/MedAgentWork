# -*- coding: utf-8 -*-
"""导出 learning_value 门禁的逐题修复清单（按模块分组）。用法: python lv_fixlist.py [--out 目录]"""
import json, pathlib, sys, argparse
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from check_learning_value import check_item, _quote_supported  # noqa

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=str(ROOT / "中间产物/batch055/lv_fix"))
a = ap.parse_args()
outdir = pathlib.Path(a.out); outdir.mkdir(parents=True, exist_ok=True)

items = json.load(open(ROOT / "中间产物/batch055/ALL_questions.json", encoding="utf-8"))
groups = {}
stat = {"total": 0, "R17_kt": 0, "R16": 0, "other": 0}
for q in items:
    r = check_item(q)
    bad = [i for i in r.get("issues", [])]
    if not bad:
        continue
    ent = {
        "id": q["id"], "module": q["module"], "type": q["type"], "topic": q.get("topic", ""),
        "stem": q["stem"], "answer": q["answer"],
        "answer_text": next((o["text"] for o in q["options"] if o["label"] == q["answer"]), ""),
        "key_takeaway_now": q.get("learning_value", {}).get("key_takeaway", ""),
        "source_quote_now": q.get("learning_value", {}).get("source_quote", ""),
        "source_page": q.get("source_page", ""),
        "issues": [{"rule": i["rule"], "detail": i["detail"]} for i in bad],
    }
    rules = {i["rule"] for i in bad}
    stat["total"] += 1
    if "R17" in rules and any("key_takeaway" in i["detail"] for i in bad if i["rule"] == "R17"):
        stat["R17_kt"] += 1
    if "R16" in rules:
        stat["R16"] += 1
    if rules - {"R16", "R17"}:
        stat["other"] += 1
    groups.setdefault(q["module"], []).append(ent)

print("需修题数:", stat)
for m, lst in sorted(groups.items()):
    p = outdir / f"{m}.json"
    json.dump(lst, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    kinds = {}
    for e in lst:
        for i in e["issues"]:
            kinds[i["rule"] + ":" + ("kt" if "key_takeaway" in i["detail"] else "other")] = kinds.get(i["rule"] + ":" + ("kt" if "key_takeaway" in i["detail"] else "other"), 0) + 1
    print(f"{m}: {len(lst)} 题  {kinds}")