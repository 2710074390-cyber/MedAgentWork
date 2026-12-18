import json, pathlib, datetime

ROOT = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork")
p = ROOT / "workflow_state.json"
state = json.loads(p.read_text(encoding="utf-8"))
b = state["batch051"]
b["status"] = "APPROVED"
b["gates"] = {
    "a5": "PASS seq=13（KP 40/40、详细度 1.00、32 卡）",
    "r0": "PASS seq=14",
    "r1": "PASS seq=16",
    "r2": "PASS seq=17（tests 602 全绿、评分卡 4.66 ADVISORY_PASS、概念图 C1–C8 全过）",
    "r3": "PASS seq=18（enforce 模式）",
    "final": "PASS seq=19（HC-9/10/11 OK、血缘五元组 PASS、R0–R3 报告齐全）",
    "r4": "PASS seq=20（发布后检查）",
}
b["deliverables"] = {
    "review": "最终产物/batch051/传染病学_教师重点浓缩版_主复习资料.md",
    "review_chars": 74749,
    "review_sha256": "1f7cc1a7bb7142768b06541818c1ab53d4ac75f0783fce422b4b2359fe3ca41d",
    "copies": [
        "最终产物/batch051/传染病学_教师重点浓缩版_主复习资料.md",
        "复习资料/传染病学教师重点版/传染病学教师重点版_主复习资料.md",
        "Obsidian产物/教师重点浓缩版/传染病学_教师重点浓缩版_主复习资料.md",
    ],
    "question_bank": "大四上/题库/传染病学·教师重点版题库_250题.md",
    "matrix": "中间产物/batch051/传染病学_教师重点覆盖矩阵.md",
    "scorecard": "reports/validate/review_scorecard_batch051.md",
}
b["content"] = {
    "modules": 8, "cards": 32, "keypoints": 40, "deep_dives": 39,
    "textbook_sidebars": 8, "case_walkthroughs": 8, "appendices": 6,
    "note": "附录F（术语同义异名对照表，HC-9）为本轮新增；正文原 71,318 字符，现 74,749 字符。",
}
b["approved_at"] = datetime.datetime.now().isoformat(timespec="seconds")
p.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
print("status", b["status"])
print(json.dumps(b["gates"], ensure_ascii=False, indent=1))
