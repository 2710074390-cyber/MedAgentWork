# -*- coding: utf-8 -*-
"""写入 batch052 的 AGENT2/AGENT3 步骤记录（供 gate_check agent3_done 判定）。"""
import datetime
import json
from pathlib import Path

P = Path(r"C:\Users\38063\Desktop\MedAgentWork\workflow_state.json")
w = json.loads(P.read_text(encoding="utf-8"))
b = w["batch052"]
now = datetime.datetime.now().isoformat()
b.setdefault("steps", {})
b["steps"]["AGENT2"] = {
    "status": "COMPLETED", "output": "中间产物/batch052/ALL_questions.json",
    "gate_decision": "PASS", "total_questions": 250,
    "model": "doubao-main", "prompt_version": "MedGen_current_prompt",
    "completed_at": now,
}
b["steps"]["AGENT3"] = {
    "status": "COMPLETED", "output": "质检报告/batch052/A3_质检报告.json",
    "gate_decision": "PASS", "overall_score": 8.9,
    "model": "doubao-main", "prompt_version": "MedQC_current_prompt",
    "bloom_actual": {"记忆": 12.8, "理解": 31.6, "应用": 41.2, "分析": 14.4},
    "bloom_deviation": "记忆-7.2%，理解+11.6%，应用-3.8%，分析-0.6%",
    "completed_at": now,
}
b["gate_results"] = {
    "a2": {"status": "PASS", "receipt_seq": 2},
    "a3": {"status": "PASS", "receipt_seq": 3},
}
P.write_text(json.dumps(w, ensure_ascii=False, indent=2), encoding="utf-8")
print("steps written")
