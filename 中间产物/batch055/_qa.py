import json
r=json.load(open("reports/validate/batch055_batch_rules.json",encoding="utf-8"))
def walk(o,k):
    out=[]
    if isinstance(o,dict):
        for a,b in o.items():
            if a==k: out.append(b)
            else: out+=walk(b,k)
    elif isinstance(o,list):
        for x in o: out+=walk(x,k)
    return out
for rule in r.get("rules",r) if isinstance(r,dict) else []:
    pass
x11=walk(r,"X11")
print(json.dumps(x11,ensure_ascii=False)[:200] if x11 else list(r)[:10])
