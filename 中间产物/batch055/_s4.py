import json,io
d=json.load(io.open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
b=[x for x in d if x["type"]=="B1"][:2]
for x in b:
    print(json.dumps({k:str(v)[:150] for k,v in x.items()},ensure_ascii=False,indent=1)); print("-----")
