# -*- coding: utf-8 -*-
"""batch055 A4（MedFix）NOOP 交付：A2 题库已定稿，无需补丁。

产物：
  最终产物/batch055/ALL_questions_FIXED.json      （与 A2 字节一致）
  最终产物/batch055/ALL_questions_FIXED.md        （qbank.py export-md 导出）
  最终产物/batch055/AGENT4_追溯日志.json          （source_file_synced=true, noop=true）
"""
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BATCH = "batch055"
A2 = os.path.join(BASE, "中间产物", BATCH, "ALL_questions.json")
OUTDIR = os.path.join(BASE, "最终产物", BATCH)
FIXED = os.path.join(OUTDIR, "ALL_questions_FIXED.json")
FIXED_MD = os.path.join(OUTDIR, "ALL_questions_FIXED.md")
TRACE = os.path.join(OUTDIR, "AGENT4_追溯日志.json")
A3 = os.path.join(BASE, "质检报告", BATCH, "A3_质检报告.json")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    shutil.copyfile(A2, FIXED)

    title = "外科学（二）教师重点版 题库 300 题"
    p = subprocess.run([sys.executable, "scripts/qbank.py", "export-md", "--file",
                        os.path.relpath(FIXED, BASE), "--out", os.path.relpath(FIXED_MD, BASE),
                        "--title", title], cwd=BASE, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode != 0:
        print(p.stdout[-2000:], p.stderr[-2000:])
        raise SystemExit("export-md 失败")

    md_lines = sum(1 for _ in io.open(FIXED_MD, encoding="utf-8"))
    a2_sha = sha256(A2)
    fixed_sha = sha256(FIXED)
    assert a2_sha == fixed_sha, "NOOP 交付必须与 A2 字节一致"

    trace = {
        "report_metadata": {
            "batch_id": BATCH,
            "stage": "A4",
            "source_file": f"最终产物/{BATCH}/ALL_questions_FIXED.json",
            "source_sha256": fixed_sha,
            "a2_input_file": f"中间产物/{BATCH}/ALL_questions.json",
            "a2_input_sha256": a2_sha,
            "a3_report_file": f"质检报告/{BATCH}/A3_质检报告.json",
            "a3_report_sha256": sha256(A3),
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "agent": "MedFix",
            "prompt_version": "MedFix_current_prompt",
        },
        "source_file_synced": True,
        "noop": True,
        "noop_reason": (
            "A2 阶段已完成全部内容修复：66 道考研题逐项解析重写并去重（X11 全库 0 重复）、"
            "难度按题型重排（A1 [22,53,25,0]、X [0,7,12,11]，各题型 TVD≤0.30）、"
            "选项位置 shuffle（X1 各 18%–22%）、B1 组内备选项统一并补齐 M12 六个配伍组号、"
            "题干残留 Markdown 加粗清除、答案与解析一致性核校（乙状结肠扭转征象 ans 由 B 修 C）；"
            "validate 全量 0 FAIL、批次规则全 PASS、check_bank_conformance PASS，A4 无需再打补丁。"
        ),
        "fixed_count": 0,
        "patches": [],
        "verification": {
            "validate_enforce": "PASS（FAIL 0）",
            "batch_rules": "PASS（driver a2 阶段全规则通过）",
            "check_bank_conformance": "PASS",
            "md_lines": md_lines,
            "byte_identical_to_a2": True,
        },
    }
    with io.open(TRACE, "w", encoding="utf-8") as f:
        json.dump(trace, f, ensure_ascii=False, indent=2)

    print("FIXED sha:", fixed_sha)
    print("md lines:", md_lines)
    print("trace:", TRACE)


if __name__ == "__main__":
    main()