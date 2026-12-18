import json, collections
d=json.load(open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
m={"记忆":"L1","理解":"L2","应用":"L3","分析":"L4"}
ct=collections.Counter((q["type"], m[q["bloom_level"]]) for q in d)
types=["A1","A2","B1","判断","X"]; tiers=["L1","L2","L3","L4"]
for t in types:
    print(t,[ct[(t,x)] for x in tiers], sum(ct[(t,x)] for x in tiers))
tot=[sum(ct[(t,x)] for t in types) for x in tiers]
g=[v/sum(tot) for v in tot]
print("global",[round(x,3) for x in g])
for t in types:
    row=[ct[(t,x)] for x in tiers]; n=sum(row); dist=[v/n for v in row]
    tvd=0.5*sum(abs(a-b) for a,b in zip(dist,g)); easy=dist[0]+dist[1]
    print(t,"tvd",round(tvd,3),"easy",round(easy,3))
