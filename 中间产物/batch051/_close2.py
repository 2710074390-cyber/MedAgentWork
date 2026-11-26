import json, pathlib, datetime
ROOT = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork")
p = ROOT / "workflow_state.json"
d = json.loads(p.read_text(encoding="utf-8"))
b = d["batch051"]
b["deliverables"] = {
    "review_md": "Obsidian产物/教师重点浓缩版/传染病学_教师重点浓缩版_主复习资料.md",
    "review_eng_copy": "复习资料/传染病学教师重点版/传染病学教师重点版_主复习资料.md",
    "review_batch_copy": "最终产物/batch051/传染病学_教师重点浓缩版_主复习资料.md",
    "question_bank_obsidian": "大四上/题库/传染病学·教师重点版题库_250题.md",
    "coverage_matrix": "中间产物/batch051/传染病学_教师重点覆盖矩阵.md",
}
b["gates"] = {
    "a5": "PASS seq=5（KP 40/40，详细度 1.00）",
    "r0": "PASS seq=4",
    "r1": "PASS seq=6",
    "r2": "WARN：内容侧全过（LV/scorecard 4.66/KC 映射已对齐）；仅 r2.tests 未过，原因是 run_tests.py 存在与本任务无关的历史导入失败",
    "r3": "内容侧全过（review_detail=PASS/LV=PASS/scorecard 4.66）；concept_graph 有 C3/C4/C7 历史 WARN → 未签 PASS",
    "final": "BLOCKED：因 r2/r3 未签 PASS 而自动阻断",
}
b["content"] = {
    "chars": 71318,
    "modules": 8,
    "cards": 32,
    "keypoints": 40,
    "deep_dives": 39,
    "textbook_asides": 8,
    "case_walkthroughs": 8,
}
b["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print("ok", b["content"])
