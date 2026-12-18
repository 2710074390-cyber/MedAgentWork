import json,sys
sys.path.insert(0,r"C:\Users\38063\Desktop\MedAgentWork")
from scripts.validate.rules_numeric import check_r2_length_ratio
rows={r["source_id"]:r for r in (json.loads(l) for l in open(r"C:\Users\38063\Desktop\MedAgentWork\question_bank\real_questions\kaoyan_items.jsonl",encoding="utf-8"))}
for sid in ["GS-2002-082","GS-2000-083","GS-2005-086"]:
    r=rows[sid]; q={"id":sid,"type":"A1","question":r["stem"],"stem":r["stem"],"answer":r["answer"],"options":{("ABCDE"[i]):o for i,o in enumerate(r["options"])}}
    print(sid, check_r2_length_ratio(q), {k:len(v) for k,v in q['options'].items()})
