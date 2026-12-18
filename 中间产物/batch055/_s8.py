import json,io
d=json.load(io.open("质检报告/batch054/A3_质检报告.json",encoding="utf-8"))
for x in d["dimensions"]: print(x)
print("----checks"); print(json.dumps(d["checks"],ensure_ascii=False,indent=1))
print("----issues"); print(json.dumps(d["issues"],ensure_ascii=False)[:800])
print("----note"); print(d["note"][:600])
