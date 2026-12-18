import json,io,sys
p=sys.argv[1]
d=json.load(io.open(p,encoding="utf-8"))
print(list(d))
for c in d.get("checks",[]):
    if c.get("status")!="PASS":
        print(c.get("id"), c.get("status"), str(c.get("message"))[:300])
