import json
p=json.load(open("中间产物/batch055/difficulty_plan.json",encoding="utf-8"))
bank={q["id"]:q for q in json.load(open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))}
for x in p["plan"]:
    if x["old"]!=x["new"]:
        q=bank[x["qid"]]
        print(x["qid"],x["type"],x["bloom"],x["old"],"->",x["new"],"|",q["topic"][:18])
