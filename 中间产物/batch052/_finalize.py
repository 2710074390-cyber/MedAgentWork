# -*- coding: utf-8 -*-
"""收尾：workflow_state 标记 COMPLETED，写入门禁回执链与交付清单。"""
import json
import shutil
from pathlib import Path

BASE = Path(r"C:\Users\38063\Desktop\MedAgentWork")

# 1) Obsidian 副本同步
obs = BASE / "Obsidian产物" / "传染病学题库" / "传染病学·教师重点版题库_250题.md"
obs.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(BASE / "最终产物" / "batch052" / "ALL_questions_FIXED.md", obs)

# 2) workflow_state
P = BASE / "workflow_state.json"
w = json.loads(P.read_text(encoding="utf-8"))
b = w["batch052"]
b["status"] = "COMPLETED"
b.setdefault("gate_results", {}).update({
    "r0": {"status": "PASS"},
    "r1": {"status": "PASS"},
    "a2": {"status": "PASS", "receipt_seq": 22},
    "a3": {"status": "PASS", "receipt_seq": 23},
    "a4": {"status": "PASS", "receipt_seq": 24},
    "lv": {"status": "PASS", "receipt_seq": 25},
    "r2": {"status": "WARN", "receipt_seq": 26},
    "r3": {"status": "PASS", "receipt_seq": 27},
    "final": {"status": "PASS", "receipt_seq": 28},
    "r4": {"status": "PASS", "receipt_seq": 29},
})
b.setdefault("deliverables", {}).update({
    "pdf": "大四上/题库/传染病学·教师重点版题库.pdf",
    "md": "大四上/题库/传染病学·教师重点版题库_250题.md",
    "site": "https://med-review-site.pages.dev/大四上/题库/传染病学·教师重点版题库.pdf",
})
b["completed_at"] = "2026-11-26T20:20:00"
w["active_batch"] = "batch052"
P.write_text(json.dumps(w, ensure_ascii=False, indent=2), encoding="utf-8")

# 3) 门禁回执汇总
led = json.loads((BASE / "最终产物" / "batch052" / "_gate_ledger.json").read_text(encoding="utf-8"))
print("gate ledger entries:", len(led.get("receipts", led) if isinstance(led, dict) else led))
print("obsidian synced:", obs.exists(), obs.stat().st_size)
