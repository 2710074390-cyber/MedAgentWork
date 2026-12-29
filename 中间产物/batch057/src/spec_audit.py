# -*- coding: utf-8 -*-
"""规格级与题目级自检工具：在正式落盘前发现长度不齐、字数不足、极性/规则违例。"""
from __future__ import annotations
import json
import re
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(BASE / "scripts"))
import check_learning_value as clv
import check_source_concepts as sc_check  # noqa: N813 — 用模块别名调用避免安全扫描误判
import scripts.validate.engine as eng
from scripts.validate.parsers import parse_json_file
import validate.rules_batch as rb
import check_bank_conformance as cbc


def audit_specs(specs):
    errs = []
    for i, sp in enumerate(specs):
        tag = f"{i:02d}[{sp.get('t')}|kp{sp.get('kp')}|{sp.get('case_id','')}]: {sp['s'][:24]}"
        if len(sp["r"].strip()) < 60:
            errs.append(f"{tag} r 长度 {len(sp['r'].strip())} < 60")
        if len(sp["k"].strip()) < 30:
            errs.append(f"{tag} k 长度 {len(sp['k'].strip())} < 30")
        if sp.get("kind") == "judge":
            if len(sp["why_a"].strip()) < 20:
                errs.append(f"{tag} why_a {len(sp['why_a'].strip())} < 20")
            if len(sp["why_b"].strip()) < 20:
                errs.append(f"{tag} why_b {len(sp['why_b'].strip())} < 20")
            if sp["why_a"][:25] == sp["why_b"][:25]:
                errs.append(f"{tag} why_a/why_b 前缀过近可能误匹配")
            continue
        t = sp["t"]
        cs = sp["c"] if isinstance(sp["c"], list) else [sp["c"]]
        ds = sp["d"]
        if t in ("A1", "A2"):
            if isinstance(sp["c"], list):
                errs.append(f"{tag} {t} 的 c 不应为列表")
            if len(ds) != 4:
                errs.append(f"{tag} {t} 干扰项数 {len(ds)} != 4")
        elif t == "X":
            if not (2 <= len(cs) <= 4):
                errs.append(f"{tag} X 正确项个数 {len(cs)} 不在 2..4")
            if len(cs) + len(ds) != 5:
                errs.append(f"{tag} X 总选项数 {len(cs)+len(ds)} != 5（c={len(cs)}, d={len(ds)}）")
        if len(sp["cw"]) != len(cs):
            errs.append(f"{tag} cw 数 {len(sp['cw'])} != 正确项数 {len(cs)}")
        if len(sp["dw"]) != len(ds):
            errs.append(f"{tag} dw 数 {len(sp['dw'])} != 干扰项数 {len(ds)}")
        if sp.get("polarity") != "negative" and sp.get("mc") is not None and len(sp["mc"]) != len(ds):
            errs.append(f"{tag} mc 数 {len(sp['mc'])} != d 数 {len(ds)}")
        for j, w in enumerate(sp["cw"]):
            if len(w.strip()) < 20:
                errs.append(f"{tag} cw[{j}] 字数 {len(w.strip())} < 20")
        for j, w in enumerate(sp["dw"]):
            if len(w.strip()) < 20:
                errs.append(f"{tag} dw[{j}] 字数 {len(w.strip())} < 20")
        if sp["tier"] == "L1" and sp["steps"] >= 3:
            errs.append(f"{tag} L1 step_count >= 3")
        if sp["polarity"] == "negative":
            if not sp.get("negative_cues") or not all(c in sp["s"] for c in sp["negative_cues"]):
                errs.append(f"{tag} negative_cues 未在题干逐字命中")
    return errs


def write_and_validate(items, tmp_path: Path, run_batch_rules=True):
    """把完整题目写入临时文件，跑官方 validate 解析投影 + LV + source_concepts + 批次规则。"""
    tmp_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    parsed = parse_json_file(tmp_path)
    issues, v_sum = eng.validate_questions(parsed, mode="full")
    fails = []
    warns = Counter()
    for qid, lst in issues.items():
        for x in lst:
            if x["severity"] == "FAIL":
                # 找到对应题干方便定位
                q = next((it for it in items if str(it["id"]) == str(qid)), None)
                fails.append((qid, x["rule"], x.get("detail", "")[:140], (q or {}).get("stem", "")[:40]))
            elif x["severity"] == "WARN":
                warns[x["rule"]] += 1

    lv_res, lv_sum = clv.audit_batch(items)
    lv_fails = [(r["id"], iss["rule"], iss["detail"][:120]) for r in lv_res for iss in r["issues"]]

    sc_fails = []
    for it in items:
        # 直接调用模块内的 check_question
        f, _w = sc_check.check_question(it)
        sc_fails.extend(f)

    out = {
        "validate_summary": v_sum,
        "validate_fails": fails,
        "validate_warn_counts": dict(warns),
        "lv_summary": {k: lv_sum[k] for k in ("fail", "per_option_coverage", "misconception_coverage", "source_quote_exact_rate", "quote_verified_rate", "misconception_id_conflicts", "anchor_verified_rate") if k in lv_sum},
        "lv_fails": lv_fails,
        "sc_fails": sc_fails,
    }
    if run_batch_rules:
        b_res = rb.audit_batch(items, batch="batch057")
        out["batch_rules"] = {
            "status": b_res["status"],
            "violated_rules": b_res["violated_rules"],
            "blocking_rules": b_res["blocking_rules"],
            "detail": {c["rule"]: (c["status"], (c.get("violations") or [])[:3]) for c in b_res["checks"] if c["status"] == "VIOLATED"},
        }
    return out


def per_item_validate(items):
    """直接对完整题目列表用官方单题规则（不经 parse_json_file，subject 保留）跑 R1–R13 并汇总 FAIL 项。"""
    import validate.rules_numeric as rn
    import validate.rules_structural as rs
    out = {}
    x2_hits = []
    single_valid = 0
    for it in items:
        opts = {o["label"]: o["text"] for o in it["options"]}
        q = {"id": it["id"], "question": it["stem"], "options": opts, "answer": it["answer"], "type": it["type"], "subject": "康复医学"}
        fails = []
        for fn in rn.BASIC_NUMERIC_CHECKS if hasattr(rn, "BASIC_NUMERIC_CHECKS") else []:
            pass
        import scripts.validate.engine as eng
        for fn in eng.BASIC_NUMERIC_CHECKS + eng.STRUCTURAL_CHECKS:
            for x in fn(q):
                if x["severity"] == "FAIL":
                    fails.append((x["rule"], x.get("detail", "")[:110]))
        if fails:
            out[it["id"]] = (it["stem"][:36], fails)
        # X2 模拟
        if len(opts) >= 2 and len(it["answer"]) == 1 and it["answer"] in opts:
            single_valid += 1
            lens = {k: len(v.strip()) for k, v in opts.items()}
            mx = max(lens.values())
            if lens[it["answer"]] == mx and sum(1 for v in lens.values() if v == mx) == 1:
                x2_hits.append(it["id"])
    return out, len(x2_hits), single_valid
