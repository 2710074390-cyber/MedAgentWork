import json
r=json.load(open("reports/validate/validate_options_report_batch055.json",encoding="utf-8"))
def g(d,*ks):
    for k in ks:
        if isinstance(d,dict) and k in d: d=d[k]
        else: return None
    return d
print("顶层键:",list(r)[:12])
print("summary:",json.dumps(r.get("summary",{}),ensure_ascii=False)[:400])
print("fail:",g(r,"counts","FAIL"),"warn:",g(r,"counts","WARN"))
