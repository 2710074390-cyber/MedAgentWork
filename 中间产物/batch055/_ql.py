import json
r=json.load(open("reports/validate/batch055_batch_rules.json",encoding="utf-8"))
d=json.load(open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
bank={q["id"]:q for q in d}
for c in r["checks"]:
    if c["rule"]=="X11":
        ids=sorted({v["qid"] for v in (c.get("violations") or [])})
        for qid in ids:
            q=bank[qid]
            whys=[p.get("why","") for p in q["learning_value"]["per_option"]]
            dup=len(whys)-len(set(whys))
            print(qid,q["module"],q["type"],q["polarity"],"重复why:",dup,"|",q["topic"][:22])
