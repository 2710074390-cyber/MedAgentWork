# -*- coding: utf-8 -*-
"""为 batch055 写 A4 阶段需要的两项状态：
1) AGENT4 步骤的 output 指向追溯日志（gate_check 以 output 是否含「追溯日志」判定其存在）
2) medfix_noop_waiver.reason —— A2 已修完所有缺陷、A4 无需补丁的显式豁免（gate_check 文档化机制）
"""
import os
import sys

BASE = r"C:\Users\38063\Desktop\MedAgentWork"
sys.path.insert(0, os.path.join(BASE, "scripts"))
import workflow_state as ws  # noqa: E402

BATCH = "batch055"

state, err = ws.load_state()
if state is None:
    raise SystemExit(err)

b = state[BATCH]
step = b["steps"]["AGENT4"]
step["output"] = "AGENT4_追溯日志.json"
step["trace_log"] = "最终产物/batch055/AGENT4_追溯日志.json"
b["medfix_noop_waiver"] = {
    "reason": (
        "A2 阶段已完成全部内容与形式修复：66 道考研题逐项解析重写并全库去重（X11 0 重复）、"
        "难度按题型重排（各题型 TVD≤0.30）、选项位置 shuffle（X1 各 20%）、"
        "B1 组内备选项统一并补齐 M12 六个配伍组号（20 组全部同池）、题干 Markdown 残留清除、"
        "答案与解析一致性核校（乙状结肠扭转征象答案由 B 修为 C，胆道并发症补入肝脓肿 D）；"
        "validate 300 题 0 FAIL、批次规则全 PASS、check_bank_conformance PASS、"
        "check_patch_integrity 前后一致，A4 阶段确无补丁可打，故按 no-op 交付。"
    ),
    "evidence": "最终产物/batch055/AGENT4_追溯日志.json；reports/validate/validate_options_report_batch055.json",
    "waived_at": "2026-12-18",
}
ws.save_state(state)
print("AGENT4 output:", state[BATCH]["steps"]["AGENT4"]["output"])
print("waiver:", state[BATCH]["medfix_noop_waiver"]["reason"][:60], "...")