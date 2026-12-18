import json
r=json.load(open("reports/validate/batch055_batch_rules.json",encoding="utf-8"))
for c in r["checks"]:
    if c["rule"] in ("X11","X12"):
        print(c["rule"], c["status"], len(c.get("violations") or c.get("issues") or []))
        v=c.get("violations") or c.get("issues") or []
        ids=sorted({x.get("qid") for x in v})
        print(" ", ids)
