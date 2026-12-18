import json,io
from collections import defaultdict
bank=json.load(io.open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
g=defaultdict(list)
for x in bank:
    if x["type"]=="B1": g[x.get("b1_group")].append(x)
print("groups",len(g),"items",sum(len(v) for v in g.values()))
bad=[]
for k,v in g.items():
    sets={tuple(t["text"] for t in (json.loads(x["options"]) if isinstance(x["options"],str) else x["options"])) for x in v}
    if len(sets)!=1 or k is None: bad.append(k)
print("bad groups:",bad)
print("sizes:",sorted(len(v) for v in g.values()))
