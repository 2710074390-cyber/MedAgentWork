import json,io,re
bank=json.load(io.open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
NEG=["不正确","错误","不符合","不宜","不是","不能","无须","无关","≠","不属","不发生","不需","无关","不伴","不会","不应"]
sus=[]
for x in bank:
    t=x["type"]
    if t not in ("A1","A2","B1","X"): continue
    lv=x["learning_value"]
    lv=json.loads(lv) if isinstance(lv,str) else lv
    per=lv.get("per_option") or []
    ans=set(x["answer"])
    for p in per:
        lab=p.get("label")
        w=str(p.get("why") or p.get("reason") or "")
        neg=any(k in w for k in NEG)
        if lab in ans and neg:
            sus.append((x["id"],t,"ANS负面措辞",lab,x["answer"],w[:70]))
        if lab not in ans and not neg and len(w)>0:
            sus.append((x["id"],t,"错项无否定",lab,x["answer"],w[:70]))
print(len(sus))
for s in sus[:40]: print(s)
