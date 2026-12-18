# -*- coding: utf-8 -*-
"""把 difficulty_plan.json 的换档落到各 spec 源文件（按题序第 N 个 d="Lx" 替换）。

安全性：每个 spec 里每条题恰好一个 `d="Lx"`，且顺序与 ITEMS 一致（已核：d 计数 == 题数）。
只改换档题，其余字节不动。
"""
import json, pathlib, re, importlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / "中间产物/batch055"
sys.path.insert(0, str(HERE))

plan = json.load(open(HERE / "difficulty_plan.json", encoding="utf-8"))["plan"]
sel = {x["id"]: x["module"] for x in json.loads((HERE / "kaoyan_selection.json").read_text(encoding="utf-8"))}

MODS = sorted(int(p.stem.split("_m")[-1]) for p in (HERE / "specs").glob("spec_m*.py"))
items = []
for m in MODS:
    mod = importlib.import_module(f"specs.spec_m{m:02d}")
    for k, raw in enumerate(mod.ITEMS):
        items.append({"module": m, "order": k, "idx": k, "t": raw["t"], "src": f"spec_m{m:02d}"})
ky = importlib.import_module("specs.spec_ky")
for k, raw in enumerate(ky.ITEMS):
    items.append({"module": sel[raw["ko"]["source_id"]], "order": 100 + k, "idx": k,
                  "t": raw["t"], "src": "spec_ky"})
tord = {"A1": 0, "A2": 1, "B1": 2, "判断": 3, "X": 4}
items.sort(key=lambda x: (x["module"], tord[x["t"]], x["order"]))
for i, it in enumerate(items, 1):
    it["qid"] = f"batch055-Q{i:03d}"

want = {p["qid"]: p["new"] for p in plan if p["old"] != p["new"]}
by_spec = {}
for it in items:
    if it["qid"] in want:
        by_spec.setdefault(it["src"], {})[it["idx"]] = want[it["qid"]]

total = 0
for spec, changes in by_spec.items():
    path = HERE / "specs" / f"{spec}.py"
    text = path.read_text(encoding="utf-8")
    matches = list(re.finditer(r'\bd="L[1-4]"', text))
    assert len(matches) == len([x for x in items if x["src"] == spec]), (spec, len(matches))
    # 从后往前替换，避免偏移错位
    for idx in sorted(changes, reverse=True):
        m = matches[idx]
        text = text[:m.start()] + f'd="{changes[idx]}"' + text[m.end():]
    path.write_text(text, encoding="utf-8")
    total += len(changes)
    print(f"{spec}: 换档 {len(changes)} 题 -> {sorted(changes)}")
print("合计换档", total, "题")