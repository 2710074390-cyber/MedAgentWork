# -*- coding: utf-8 -*-
"""登记 batch052（题库批次）到 workflow_state.json。"""
import copy
import datetime
import json
import pathlib

p = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork\workflow_state.json")
w = json.loads(p.read_text(encoding="utf-8"))
base = copy.deepcopy(w["batch050"])
base.update({
    "batch_id": "batch052",
    "subject": "传染病学",
    "created": datetime.datetime.now().isoformat(),
    "status": "IN_PROGRESS",
    "workflow": "Agent 2(MedGen)->Agent 3(MedQC)->Agent 4(MedFix)",
    "product_types": ["question_bank"],
    "note": ("batch052：按 workflow_state 卷面比例重排（A1 85 / A2 62 / 判断 59 / X 15 / 案例 29），"
             "选项位置随机化、多选正确项 2/3/4 混合、判断题真值 30:29；替代 batch050 题库。"),
    "steps": {},
    "deliverables": {},
    "gates": {},
})
w["batch052"] = base
w["active_batch"] = "batch052"
p.write_text(json.dumps(w, ensure_ascii=False, indent=2), encoding="utf-8")
print("registered; type_distribution =", base.get("type_distribution"))
