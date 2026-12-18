import json
r=json.load(open("reports/validate/batch055_batch_rules.json",encoding="utf-8"))
for c in r["checks"]:
    if c["rule"]=="X11":
        v=c.get("violations") or []
        print("违例",len(v))
        for x in v[:8]: print(" ",x)
