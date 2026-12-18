import json,io
d=json.load(io.open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
for x in d[:12]:
    if x["id"] in ("batch055-Q002","batch055-Q010"):
        print(x["id"], json.dumps(x["concepts"],ensure_ascii=False))
