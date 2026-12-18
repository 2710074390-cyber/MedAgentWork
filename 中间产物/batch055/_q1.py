import json
d=json.load(open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
pat="题干要求选出不正确"
n=sum(1 for q in d for p in q["learning_value"]["per_option"] if pat in (p.get("why") or ""))
qs=sum(1 for q in d if pat in q["explanation"])
tot=sum(len(q["learning_value"]["per_option"]) for q in d)
print("per_option 行含模板:",n,"| 涉及题:",qs,"| 总行:",tot)
