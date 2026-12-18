import json,io,sys
d=json.load(io.open(sys.argv[1],encoding="utf-8"))
for c in d["checks"]:
    if c.get("status") in ("FAIL","WARN"):
        print("==",c.get("id"),c.get("status"))
        print("  msg:",str(c.get("message"))[:400])
        det=c.get("details") or {}
        print("  det:",json.dumps(det,ensure_ascii=False)[:600])
