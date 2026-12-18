import json,io,re
bank=json.load(io.open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
kw=["滤泡状","未分化","TNM","连枷","急救","肋骨骨折","甲状腺癌","肺癌"]
for x in bank:
    s=(x.get("stem") or x.get("question") or "")+" "+str([o.get("text") for o in (json.loads(x["options"]) if isinstance(x["options"],str) else x["options"])])
    hit=[k for k in kw if k in s]
    if hit: print(x["id"],x["type"],x.get("keypoint_ref"),"|",hit,"|",(x.get("stem") or x.get("question"))[:70])
