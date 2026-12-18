# -*- coding: utf-8 -*-
"""给 pilot_baseline.py 的 BATCH_INPUTS 加 batch052 条目。"""
from pathlib import Path

p = Path(r"C:\Users\38063\Desktop\MedAgentWork\scripts\pilot_baseline.py")
s = p.read_text(encoding="utf-8")

if '"batch052"' in s:
    print("already patched")
else:
    anchor = '    "batch051": {'
    i = s.find(anchor)
    j = s.find("\n}", i)
    entry = '''    "batch052": {
        # batch052：传染病学题库按卷面比例重排（复习资料沿用 batch051 TKC 版）
        "review": "最终产物/batch051/传染病学_教师重点浓缩版_主复习资料.md",
        "questions": "最终产物/batch052/ALL_questions_FIXED.json",
        "keypoints": "输入素材/大四上/传染病学/传染病学_教师重点_锚定清单_20261126.md",
        "blueprint": "中间产物/batch052/出题蓝图_batch052.md",
        "learning_value": "质检报告/batch052/lv/LV_learning_value.json",
        "pilot": "中间产物/batch050/pilot/kc_registry.json",
    }'''
    s = s[:j + 1] + entry + s[j + 1:]
    p.write_text(s, encoding="utf-8")
    print("patched batch052 entry")
