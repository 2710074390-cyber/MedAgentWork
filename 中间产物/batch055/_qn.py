import json
d=json.load(open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
bad=[]
for q in d:
    if q["type"]=="判断": continue
    whys=[p.get("why","") for p in q["learning_value"]["per_option"]]
    if len(set(whys))<len(whys): bad.append((q["id"],q["type"],len(whys)-len(set(whys))))
print("有重复 why 的题数:",len(bad))
from collections import Counter
print(Counter(t for _,t,_ in bad))
print([b[0] for b in bad])
