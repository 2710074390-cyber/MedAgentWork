# -*- coding: utf-8 -*-
"""按 spec 源文件路由 learning_value 修复任务：输出 lv_fix/by_spec_<spec>.json"""
import json, pathlib, sys, importlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from check_learning_value import check_item  # noqa

HERE = ROOT / "中间产物/batch055"
MODS = sorted(int(p.stem.split("_m")[-1]) for p in (HERE / "specs").glob("spec_m*.py"))
sel = {x["id"]: x["module"] for x in json.loads((HERE / "kaoyan_selection.json").read_text(encoding="utf-8"))}
items = []
for m in MODS:
    mod = importlib.import_module(f"specs.spec_m{m:02d}")
    for k, raw in enumerate(mod.ITEMS):
        it = dict(raw); it["_module"] = m; it["_order"] = k; it["_src"] = f"spec_m{m:02d}"; items.append(it)
ky = importlib.import_module("specs.spec_ky")
for k, raw in enumerate(ky.ITEMS):
    it = dict(raw); it["_module"] = sel[it["ko"]["source_id"]]; it["_order"] = 100 + k; it["_src"] = "spec_ky"
    items.append(it)
tord = {"A1": 0, "A2": 1, "B1": 2, "判断": 3, "X": 4}
items.sort(key=lambda x: (x["_module"], tord[x["t"]], x["_order"]))

bank = json.load(open(HERE / "ALL_questions.json", encoding="utf-8"))
assert len(bank) == len(items), (len(bank), len(items))

out = {}
for i, (it, q) in enumerate(zip(items, bank), 1):
    assert q["id"] == f"batch055-Q{i:03d}"
    r = check_item(q)
    if not r.get("issues"):
        continue
    e = {
        "bank_id": q["id"], "spec": it["_src"], "module": q["module"], "qtype": q["type"],
        "topic": q.get("topic", ""), "stem": q["stem"], "answer": q["answer"],
        "answer_text": next((o["text"] for o in q["options"] if o["label"] == q["answer"]), ""),
        "spec_take": it.get("take", ""), "spec_exp": it.get("exp", "")[:120],
        "spec_quote": it.get("q", ""), "spec_page": it.get("p"),
        "issues": [{"rule": x["rule"], "detail": x["detail"]} for x in r["issues"]],
    }
    out.setdefault(it["_src"], []).append(e)

d = HERE / "lv_fix"; d.mkdir(exist_ok=True)
tot = 0
for s, lst in sorted(out.items()):
    json.dump(lst, open(d / f"by_spec_{s}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    kinds = {}
    for x in lst:
        for i in x["issues"]:
            key = i["rule"] + ("-kt" if "key_takeaway" in i["detail"] else "-rat" if "correct_rationale" in i["detail"] else "-why" if " 的 why" in i["detail"] else "-other")
            kinds[key] = kinds.get(key, 0) + 1
    tot += len(lst)
    print(f"{s}: {len(lst):3d} 题 {kinds}")
print("合计需修", tot)