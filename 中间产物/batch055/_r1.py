import json
d=json.load(open("workflow_state.json",encoding="utf-8"))
b=d["batches"]["batch054"]
for e in b.get("lineage",[]):
    print(json.dumps(e,ensure_ascii=False)[:600]); print()
