import json,io
d=json.load(io.open("最终产物/batch054/AGENT4_追溯日志.json",encoding="utf-8"))
print(json.dumps(d,ensure_ascii=False)[:1500])
print("KEYS:",list(d))
