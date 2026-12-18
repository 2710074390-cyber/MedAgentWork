import json,io
from collections import defaultdict
bank=json.load(io.open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
g=defaultdict(list)
for x in bank:
    if x["type"]=="B1": g[x.get("b1_group")].append(x)
for name,v in g.items():
    if len(v)>2 or name in ("B1-M02-03",):
        print("==",name,len(v))
        for x in v:
            o=json.loads(x["options"]) if isinstance(x["options"],str) else x["options"]
            print("  ",x["id"],x["answer"],"|",(x["stem"] or "")[:40],"|",[t["text"][:14] for t in o])
