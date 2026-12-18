import json,io,re
bank=json.load(io.open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
hit=[(x["id"],x["stem"][:80]) for x in bank if "**" in x["stem"] or "__" in x["stem"]]
print(len(hit))
for h in hit: print(h)
