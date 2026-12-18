import json
d=json.load(open("workflow_state.json",encoding="utf-8"))
b=d.get("batches",{}).get("batch055") or d.get("batch055")
print("keys:", list(b) if isinstance(b,dict) else type(b))
lin=b.get("lineage") if isinstance(b,dict) else None
print("lineage entries:", len(lin) if isinstance(lin,list) else lin)
if isinstance(lin,list):
    for e in lin[:6]: print({k:(str(v)[:18]) for k,v in e.items()})
