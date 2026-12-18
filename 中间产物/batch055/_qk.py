import json, importlib, sys
sys.path.insert(0,".")
HERE="."
plan=json.load(open("difficulty_plan.json",encoding="utf-8"))["plan"]
sel={x["id"]:x["module"] for x in json.loads(open("kaoyan_selection.json",encoding="utf-8").read())}
MODS=sorted(int(p.split("_m")[-1][:-3]) for p in __import__("glob").glob("specs/spec_m*.py"))
items=[]
for m in MODS:
    mod=importlib.import_module(f"specs.spec_m{m:02d}")
    for k,raw in enumerate(mod.ITEMS):
        items.append({"module":m,"order":k,"t":raw["t"],"src":f"spec_m{m:02d}"})
ky=importlib.import_module("specs.spec_ky")
for k,raw in enumerate(ky.ITEMS):
    items.append({"module":sel[raw["ko"]["source_id"]],"order":100+k,"t":raw["t"],"src":"spec_ky"})
tord={"A1":0,"A2":1,"B1":2,"判断":3,"X":4}
items.sort(key=lambda x:(x["module"],tord[x["t"]],x["order"]))
for i,it in enumerate(items,1): it["qid"]=f"batch055-Q{i:03d}"
want={p["qid"]:p["new"] for p in plan if p["old"]!=p["new"]}
by={}
for it in items:
    if it["qid"] in want: by.setdefault(it["src"],{})[it["order"]]=want[it["qid"]]
import collections
cnt={s:sum(1 for x in items if x["src"]==s) for s in by}
for s in by: print(s,"changes",sorted(by[s]),"总数",cnt[s])
