import json,io
d=json.load(io.open("reports/validate/validate_options_report_batch055.json",encoding="utf-8"))
for it in d.get("issues",[]):
    lv=(it.get("level") or it.get("severity") or "").upper()
    if lv=="FAIL":
        print(json.dumps(it,ensure_ascii=False)[:500])
