import json
d=json.load(open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
for qid in ("batch055-Q280","batch055-Q300"):
    q=[x for x in d if x["id"]==qid][0]
    print("==",qid,q["module"],q["topic"])
    print("stem:",q["stem"])
    lv=q["learning_value"]
    print("quote:",lv["source_quote"],"| page",q["source_page"])
    ta=q["teacher_anchor"]
    print("anchor_len",len(ta),"| anchor_head:",ta[:120])
    print("quote_in_anchor:",lv["source_quote"] in ta)
