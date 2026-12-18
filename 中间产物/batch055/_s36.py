import json,io
d=json.load(io.open("中间产物/batch055/_tmp_m10b.json",encoding="utf-8"))
x=d[18]
print(x["id"],x["type"],x["answer"],x["stem"][:60])
for o in (json.loads(x["options"]) if isinstance(x["options"],str) else x["options"]):
    print("  ",o["label"],len(o["text"]),o["text"])
