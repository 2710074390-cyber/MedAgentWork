import json, collections
d=json.load(open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
ct=collections.Counter((q["type"],q["difficulty_tier"]) for q in d)
types=["A1","A2","B1","判断","X"]; tiers=["L1","L2","L3","L4"]
print("type  " + "  ".join(f"{t:>4}" for t in tiers) + "  total")
for t in types:
    row=[ct[(t,x)] for x in tiers]
    print(f"{t:<5} " + "  ".join(f"{v:>4}" for v in row) + f"  {sum(row):>5}")
tot=[sum(ct[(t,x)] for t in types) for x in tiers]
print("ALL   " + "  ".join(f"{v:>4}" for v in tot) + f"  {sum(tot):>5}")
print("share " + "  ".join(f"{v/len(d)*100:3.0f}%" for v in tot))
print("step_count dist:", collections.Counter((q["difficulty_tier"],q["step_count"]) for q in d))
