import json
d=json.load(open("workflow_state.json",encoding="utf-8"))
print(list(d)[:8])
b=d.get("batch054")
print(type(b))
if isinstance(b,dict):
    for e in b.get("lineage",[])[:4]:
        print(json.dumps(e,ensure_ascii=False)[:500]);print()
