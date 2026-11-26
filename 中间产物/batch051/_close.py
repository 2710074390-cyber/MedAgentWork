import json, pathlib, datetime
ROOT = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork")
p = ROOT / "workflow_state.json"
d = json.loads(p.read_text(encoding="utf-8"))
b = d["batch051"]
b["status"] = "DELIVERED"
b["review_standard"] = "TKC v1.0"
b["deliverables"] = {
    "review_md": "Obsidian产物/教师重点浓缩版/传染病学_教师重点浓缩版_主复习资料.md",
    "review_eng_copy": "复习资料/传染病学教师重点版/传染病学教师重点版_TKC_主复习资料.md",
    "review_batch_copy": "最终产物/batch051/传染病学_教师重点浓缩版_主复习资料.md",
    "question_bank_obsidian": "大四上/题库/传染病学·教师重点版题库_250题.md",
    "coverage_matrix": "中间产物/batch051/传染病学_教师重点覆盖矩阵.md",
}
b["gates"] = {
    "a5": "PASS seq=3 (KP 40/40, DETAIL 1.00)",
    "r0": "PASS seq=4",
    "r1": "WARN (kc_registry advisory: 题库沿用 batch050，映射未按 batch051 重算)",
    "r2_r3_final": "BLOCKED by r2.item_learning_value（learning_value 报告按批次绑定，review-only 批次无本批 LV 报告）",
}
b["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
b["note"] = "TKC 浓缩版替代 batch050 BPA 版本；batch050 旧产物保留不动。"
p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print(b["status"], sorted(b["deliverables"]))
