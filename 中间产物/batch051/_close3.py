import json, pathlib, datetime
ROOT = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork")
p = ROOT / "workflow_state.json"
d = json.loads(p.read_text(encoding="utf-8"))
b = d["batch051"]
b["gates"] = {
    "a5": "PASS seq=5（KP 40/40，详细度 1.00）",
    "r0": "PASS seq=4",
    "r1": "PASS seq=6",
    "r2": "WARN（内容项全过：LV PASS / 评分卡 4.66 / KC 映射通过 / tests 602 全绿；仅 concept_graph C3+C4 历史题库告警）",
    "r3": "WARN（同上，仅 C3+C4）",
    "final": "BLOCKED（r2/r3 因 C3+C4 未签 PASS）",
}
b["fixes_this_round"] = [
    "安装 pytest（6 个测试文件导入失败的真实根因），run_tests.py 602 通过 / 0 失败",
    "重建 reports/compliance/license_matrix_20261102.json 快照，修复 test_public_gate 现扫/快照不一致",
    "concept_graph 4 张无题卡标记 content_only（C7 转 PASS）",
    "quality_gate 复习详细度对 TKC 产物按浓缩档判定，不再用九槽位算出 0%",
]
b["open_blockers"] = {
    "C3": "2/400 题无主概念（batch040-M03-A2-005 桑葚状下鼻甲、batch040-M05-A1-007 嗓音功能检查）——对应 KC 卡在图中不存在，需补卡或撤题",
    "C4": "A2+ 多标签率 29.8% < 60%——题库按一题一锚点生成、无 HC-27 concepts[]；检查器自述需改出题契约才可能达标",
}
b["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print("ok")
