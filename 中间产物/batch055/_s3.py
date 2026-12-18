import json,io
d=json.load(io.open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
print(len(d))
print(json.dumps({k:(str(v)[:90]) for k,v in d[0].items()},ensure_ascii=False,indent=1))
