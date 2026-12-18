import json, collections
d=json.load(open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
for t in ["A1","A2","B1","判断","X"]:
    c=collections.Counter(q["difficulty_tier"] for q in d if q["type"]==t)
    print(t, dict(sorted(c.items())), sum(c.values()))
