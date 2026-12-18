import json,io
d=json.load(io.open(".tmp/gc_a4.json",encoding="utf-8"))
print(list(d))
for k,v in d.items():
    if k in ("results","gates","checks"):
        for r in v:
            print(r.get("gate"), r.get("status"), r.get("reason") or r.get("code"))
