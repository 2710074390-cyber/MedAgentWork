import json,io
d=json.load(io.open("workflow_state.json",encoding="utf-8"))
b=d["batch055"]
for k in ["subject","chapter","exam_type","product_types","p9_mode"]:
    print(k,"=",b.get(k))
