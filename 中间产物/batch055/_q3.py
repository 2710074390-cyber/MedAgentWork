import json
d=json.load(open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
q=[x for x in d if x["id"]=="batch055-Q300"][0]
print(q["teacher_anchor"])
