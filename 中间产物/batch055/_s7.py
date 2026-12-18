import json,io
d=json.load(io.open("reports/validate/validate_options_report_batch055.json",encoding="utf-8"))
print(list(d)[:12])
for k in ["summary","stats","meta"]:
    if k in d: print(k, json.dumps(d[k],ensure_ascii=False)[:400])
