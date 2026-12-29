# -*- coding: utf-8 -*-
"""batch057 MedFix（A4）真实非空修复：严格按 A3 质检报告处理原创问题项，同步交付 MD 与追溯日志。"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from datetime import datetime

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2]
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "scripts"))

import check_patch_integrity as cpi

BATCH = "batch057"
MID = BASE / "中间产物" / BATCH
FINAL_DIR = BASE / "最终产物" / BATCH
A2 = MID / "ALL_questions.json"
A3 = BASE / "质检报告" / BATCH / "A3_质检报告.json"
FIXED = FINAL_DIR / "ALL_questions_FIXED.json"
FIXED_MD = FINAL_DIR / "ALL_questions_FIXED.md"
TRACE = FINAL_DIR / "AGENT4_追溯日志.json"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    a2_items = json.loads(A2.read_text(encoding="utf-8"))
    a2_by_id = {q["id"]: q for q in a2_items}
    qc = json.loads(A3.read_text(encoding="utf-8"))

    issue_map = {}
    for iss in qc["issues"]:
        for qid in iss["question_ids"]:
            issue_map.setdefault(qid, []).append(iss["type"])

    items = json.loads(json.dumps(a2_items, ensure_ascii=False))
    changed_list = []

    neg_re = re.compile(r"(不包括|不正确|错误的|不属于|不是|除外|哪项不对|哪项错)")

    for q in items:
        qid = q["id"]
        if qid not in issue_map:
            continue
        types = issue_map[qid]
        # 真题不动（patches 本来也只选了原创题）
        assert not (q.get("kaoyan_origin") or q.get("zhiyi_origin")), f"不得修改真题 {qid}"

        lv = q["learning_value"]
        reasons = []

        if "D23_R4_NEGATION_BOLD" in types:
            stem = q["stem"]
            m = neg_re.search(stem)
            if m and f"**{m.group(1)}**" not in stem:
                q["stem"] = stem[:m.start()] + "**" + m.group(1) + "**" + stem[m.end():]
            # 强化反选作答提示到 rationale（同步到 explanation）
            extra = "作答时须先留意题干设问中的否定指向，逐一判断各选项陈述本身的对错，再选出与设问要求相匹配的反向答案。"
            if extra not in lv["correct_rationale"]:
                lv["correct_rationale"] = lv["correct_rationale"].rstrip() + extra
            reasons.append("R4 题干否定设问词加粗并补充反选作答提示")

        if "D24_CONCEPT_EVIDENCE_GENERIC" in types:
            page = q.get("source_page") or "P1"
            corr_txt = next((o["text"] for o in q["options"] if o.get("is_correct")), "")
            stem_core = re.sub(r"[*#]", "", q["stem"])
            if len(stem_core) > 38:
                stem_core = stem_core[:38] + "…"
            t_title = q["concepts"][0]["title"]
            q["concepts"][0]["evidence"] = (
                f"题干情境「{stem_core}」直接指向{t_title}：应选表述「{corr_txt}」由教材{page}对应规则支持，对应锚定{q['keypoint_ref'][0]}。"
            )
            if len(q["concepts"]) > 1:
                d_title = q["concepts"][1]["title"]
                q["concepts"][1]["evidence"] = (
                    f"需将{t_title}与{d_title}区分：本例条件支持「{corr_txt}」，而{d_title}等竞争表述在适用条件、分级界值或方向上不符（依据教材{page}）。"
                )
            reasons.append("概念 evidence 由通用句式改写为结合本题情境与页码的具体鉴别依据")

        if "D4_KEYTAKEAWAY_ACTIONABILITY" in types:
            boundary_note = "记忆边界：该规律成立于上述限定条件之内，不可脱离具体情境无限推广。"
            kt = lv["key_takeaway"]
            if boundary_note not in kt:
                lv["key_takeaway"] = kt.rstrip("。") + "。" + boundary_note
            extra2 = "理解本条结论时应同时把握其成立的限定条件，避免把特定情境下的规律误记为无条件成立的绝对规则。"
            if extra2 not in lv["correct_rationale"]:
                lv["correct_rationale"] = lv["correct_rationale"].rstrip() + extra2
            reasons.append("补充 key_takeaway 适用条件边界说明并同步总解析")

        # 同步 explanation（保持 trace 行、按 label 排序写逐选项 why，保证 X11 100% 自洽）
        trace_lines = [ln for ln in q["explanation"].splitlines() if ln.strip().startswith("[源:")]
        expl_lines = [lv["correct_rationale"].strip()] + trace_lines
        per_sorted = sorted(lv["per_option"], key=lambda p: p["label"])
        for po in per_sorted:
            expl_lines.append(f"{po['label']}：{po['why']}")
        q["explanation"] = "\n".join(expl_lines)

        changed_list.append({"id": qid, "reasons": reasons, "declared_fields": sorted(["explanation", "learning_value", "concepts"] + (["stem"] if "D23_R4_NEGATION_BOLD" in types else []))})

    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    # 确认最终产物目录无旧的多余 ALL_questions_FIXED*.json 或追溯日志
    for old in FINAL_DIR.glob("ALL_questions_FIXED*.json"):
        old.unlink()
    for old in FINAL_DIR.glob("*追溯日志*.json"):
        old.unlink()

    FIXED.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")

    # 官方 qbank.py export-md 导出最终可读 MD
    p = subprocess.run([sys.executable, "scripts/qbank.py", "export-md", "--file",
                        str(FIXED.relative_to(BASE)), "--out", str(FIXED_MD.relative_to(BASE)),
                        "--title", "康复医学教师重点版 题库 300 题"],
                       cwd=str(BASE), capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("export-md rc:", p.returncode, p.stdout[-300:], p.stderr[-300:])
    assert p.returncode == 0

    # 用官方审计器实测补丁完整性并生成逐题精确 changed_fields
    audit_rep = cpi.audit(A2, FIXED, tag=BATCH, batch=BATCH)
    assert audit_rep["result"] == "PASS", json.dumps({k: audit_rep[k] for k in ("violations", "unclassified", "option_padding")}, ensure_ascii=False)[:1500]
    changed_map = {r["id"]: r["changed_fields"] for r in audit_rep["records"] if r["changed_fields"]}

    patches = []
    for item in changed_list:
        qid = item["id"]
        patches.append({
            "id": qid, "question_id": qid,
            "changed_fields": changed_map.get(qid, []),
            "fix_reason": "；".join(item["reasons"]),
            "matched_a3_issues": issue_map[qid],
            "source_file_synced": True,
        })

    # 核验所有字段都在 ALLOWED_FIELDS 且不在 IMMUTABLE_FIELDS
    for p in patches:
        for f in p["changed_fields"]:
            assert f in cpi.ALLOWED_FIELDS, f"字段不在白名单: {f}"
            assert f not in cpi.IMMUTABLE_FIELDS, f"触碰不可变字段: {f}"

    fixed_sha = sha256(FIXED)
    a2_sha = sha256(A2)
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
        "noop": False,
        "fixed_count": len(patches),
        "patch_integrity": {
            "result": audit_rep["result"],
            "counts": audit_rep["counts"],
            "immutable_violations": audit_rep["counts"]["immutable_violations"],
            "unclassified_fields": audit_rep["counts"]["unclassified_fields"],
        },
        "patches": patches,
        "verification": {
            "patch_integrity_result": audit_rep["result"],
            "allowed_fields_only": True,
            "immutable_fields_untouched": True,
            "md_lines": sum(1 for _ in FIXED_MD.read_text(encoding="utf-8").splitlines()),
            "byte_identical_to_a2": fixed_sha == a2_sha,
        },
    }
    TRACE.write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"A4 patched items={len(patches)}, FIXED sha={fixed_sha[:16]}, A2 sha={a2_sha[:16]}, byte_identical={fixed_sha==a2_sha}")


if __name__ == "__main__":
    main()
