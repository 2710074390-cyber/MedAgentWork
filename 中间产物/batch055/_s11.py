import json,io,re
from collections import defaultdict
bank=json.load(io.open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
g=defaultdict(list)
for x in bank:
    if x["type"]=="B1": g[x.get("b1_group")].append(x)
print("groups",len(g),"items",sum(len(v) for v in g.values()))
sizes=sorted(len(v) for v in g.values()); print("sizes",sizes[:5],"...",sizes[-5:])
for name,v in list(g.items())[:4]:
    print("==",name,len(v))
    for x in v:
        o=json.loads(x["options"]) if isinstance(x["options"],str) else x["options"]
        print("  ",x["id"],x["answer"],"|",[t["text"] for t in o][:5])
tot_same=0
for name,v in g.items():
    sets={tuple(sorted(t["text"] for t in (json.loads(x["options"]) if isinstance(x["options"],str) else x["options"]))) for x in v}
    if len(sets)==1: tot_same+=1
print("groups with identical option set:",tot_same,"/",len(g))
uni=[len({t["text"] for x in v for t in (json.loads(x["options"]) if isinstance(x["options"],str) else x["options"])}) for v in g.values()]
print("union sizes",sorted(uni))
