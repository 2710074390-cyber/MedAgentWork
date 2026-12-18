# -*- coding: utf-8 -*-
"""生成 A4 追溯日志 + 注册 AGENT4 步骤（batch052，无补丁 noop 批次）。"""
import datetime
import hashlib
import json
from pathlib import Path

BASE = Path(r"C:\Users\38063\Desktop\MedAgentWork")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


bank = BASE / "中间产物" / "batch052" / "ALL_questions.json"
fixed = BASE / "最终产物" / "batch052" / "ALL_questions_FIXED.json"
qc = BASE / "质检报告" / "batch052" / "A3_质检报告.json"

# 1) FIXED.json = 中间产物题库（零补丁）
fixed.write_bytes(bank.read_bytes())

# 2) 追溯日志
trace = {
    "report_metadata": {
        "batch_id": "batch052",
        "stage": "A4",
        "source_file": "最终产物/batch052/ALL_questions_FIXED.json",
        "source_sha256": sha(fixed),
        "a2_input_file": "中间产物/batch052/ALL_questions.json",
        "a2_input_sha256": sha(bank),
        "a3_report_file": "质检报告/batch052/A3_质检报告.json",
        "a3_report_sha256": sha(qc),
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "agent": "MedFix",
        "prompt_version": "MedFix_current_prompt",
    },
    "source_file_synced": True,
    "noop": True,
    "noop_reason": "A2/A3 阶段已将题库改到位（比例重排、选项位置随机化、多选组合、判断题真值、Q119/Q120 去重），A4 无需再打补丁",
    "fixed_count": 0,
    "patches": [],
    "verification": {
        "validate_enforce": "PASS（R 规则 FAIL 0，X1/X2/X5/X5-A/X6/X7/X8/X9/X10/X11/X12/S-STRUCT 全 PASS）",
        "check_bank_conformance": "PASS（题型分布=workflow_state 85/62/59/15/29；X1/X7/X10 合规；判断题 30:29；多选 2/3/4 混合）",
        "md_lines": 7463,
    },
}
(BASE / "最终产物" / "batch052" / "AGENT4_追溯日志.json").write_text(
    json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")

# 3) workflow_state AGENT4 步骤
P = BASE / "workflow_state.json"
w = json.loads(P.read_text(encoding="utf-8"))
b = w["batch052"]
b.setdefault("steps", {})
b["steps"]["AGENT4"] = {
    "status": "COMPLETED",
    "output": "最终产物/batch052/AGENT4_追溯日志.json",
    "gate_decision": "PASS",
    "noop": True,
    "fixed_count": 0,
    "model": "doubao-main",
    "prompt_version": "MedFix_current_prompt",
    "completed_at": datetime.datetime.now().isoformat(),
}
b.setdefault("deliverables", {}).update({
    "json": "最终产物/batch052/ALL_questions_FIXED.json",
    "md": "最终产物/batch052/ALL_questions_FIXED.md",
    "trace": "最终产物/batch052/AGENT4_追溯日志.json",
})
w["active_batch"] = "batch052"
P.write_text(json.dumps(w, ensure_ascii=False, indent=2), encoding="utf-8")
print("A4 trace written; fixed sha", sha(fixed)[:12])
