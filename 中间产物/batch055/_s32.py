import json,io
bank=json.load(io.open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
for x in bank:
    if x.get("b1_group")=="B1-M10-11":
        o=json.loads(x["options"]) if isinstance(x["options"],str) else x["options"]
        print(x["id"],x["answer"],"|",x["stem"][:50])
        print("   ",[t["text"] for t in o])
