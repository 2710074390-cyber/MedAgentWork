#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quality_gate.py — R0–R4 全流程质量门禁编排器（HC-25）。

设计原则
    - 只读源产物与既有报告；不修改源题库/源复习资料/workflow_state。
    - 复用已有确定性脚本（pilot_baseline / kc_registry / check_learning_value /
      review_scorecard / verify_produce_rules / check_site_freshness / check_site_links）。
    - PASS / WARN / FAIL / SKIP 必须显式记录；SKIP 不得当作 PASS。
    - advisory 模式：FAIL 降级为 WARN，退出码 0；enforce 模式：required FAIL → 退出码 1。

用法
    python scripts/quality_gate.py --stage r2 --batch batch040 --profile pilot --mode advisory
    python scripts/quality_gate.py --stage r3 --batch batch040 --profile release_teacher_keypoint --mode enforce
    python scripts/quality_gate.py --stage r0 --batch batch040 --mode advisory
"""
from __future__ import annotations

import argparse
import hashlib
import tempfile
import io
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

def _configure_stdio() -> None:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


BASE = Path(__file__).resolve().parent.parent
DEFAULT_REVIEW = BASE / "复习资料/耳鼻咽喉头颈外科学教师重点版/耳鼻咽喉头颈外科学教师重点版_主复习资料.md"
DEFAULT_KC = BASE / "中间产物/batch040/pilot/kc_registry.json"
DEFAULT_BASELINE = BASE / "中间产物/batch040/pilot/baseline_manifest.json"
DEFAULT_QUESTIONS = BASE / "最终产物/batch040/ALL_questions_FIXED.json"
DEFAULT_LEARNING_VALUE = BASE / "reports/validate/learning_value_v2_batch040_20261022.json"
DEFAULT_SCORECARD = BASE / "reports/validate/review_scorecard_ent_20261022.json"
DEFAULT_RUBRIC = BASE / "中间产物/batch040/pilot/review_score_rubric.json"
DEFAULT_POLICY = BASE / "scripts/quality_policy.json"
DEFAULT_PLAN = BASE / "reports/research/medical-review-material-optimization-research-20261022/试点项目实施计划.md"
DEFAULT_SPEC = BASE / "docs/质量管控规范.md"
DEFAULT_KEYPOINTS = BASE / "输入素材/大四上/耳鼻咽喉头颈外科学/耳鼻咽喉头颈外科学_教师重点_锚定清单_20261019.md"
DEFAULT_BLUEPRINT = BASE / "中间产物/batch040/出题蓝图_batch040.md"


ADAPTIVE_REVIEW_STATUS = "APPROVED"
ADAPTIVE_REQUIRED_CHECKS = frozenset(("adaptive_coverage", "adaptive_manual_review"))


def _nonempty_text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _path_aliases(path: Path) -> set[Path]:
    aliases = {path.absolute()}
    try:
        aliases.add(path.resolve(strict=False))
    except OSError:
        pass
    return aliases


def _output_overlaps_inputs(output: Path, inputs: list[Path]) -> bool:
    output_aliases = _path_aliases(output)
    return any(output_aliases & _path_aliases(input_path) for input_path in inputs)


def _adaptive_output_inputs(args) -> list[Path]:
    values = [args.review, args.keypoints, args.human_review]
    values.extend(args.source_text or [])
    return [Path(value) for value in values if value]


def _validate_output_paths(args, out: Path) -> str | None:
    outputs = [out, out.with_suffix(".md")]
    inputs = _adaptive_output_inputs(args) if args.profile == "release_adaptive" else []
    if any(_output_overlaps_inputs(path, inputs) for path in outputs):
        return "输出路径或派生 MD 路径不得覆盖自适应输入"
    return None


def _hash_inputs(args) -> dict:
    hashes = {}
    for name in ("questions", "review", "keypoints", "source_text", "human_review"):
        values = getattr(args, name, []) if name == "source_text" else [getattr(args, name, "")]
        if name == "source_text":
            hashes[name] = [_input_hash(value) for value in values if value and Path(value).exists()]
        else:
            value = values[0]
            try:
                hashes[name] = _input_hash(value) if value else None
            except OSError:
                hashes[name] = None
    return hashes


def _inputs_unchanged(args, before: dict) -> tuple[bool, dict]:
    after = _hash_inputs(args)
    return before == after, after


def _json_from_command_stdout(stdout: str) -> dict:
    decoder = json.JSONDecoder()
    for index in range(len(stdout) - 1, -1, -1):
        if stdout[index] != "{":
            continue
        try:
            data, end = decoder.raw_decode(stdout[index:])
        except json.JSONDecodeError:
            continue
        if stdout[index + end:].strip():
            continue
        if not isinstance(data, dict):
            raise ValueError("命令 JSON 输出必须是对象")
        return data
    raise ValueError("命令未输出可解析 JSON")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def run_cmd(cmd: list[str], timeout: int = 300) -> dict:
    try:
        proc = subprocess.run(
            cmd, cwd=BASE, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout,
        )
        return {
            "command": " ".join(cmd),
            "returncode": proc.returncode,
            "stdout": (proc.stdout or "")[-2000:],
            "stderr": (proc.stderr or "")[-2000:],
        }
    except FileNotFoundError as exc:
        return {"command": " ".join(cmd), "returncode": 127, "stdout": "", "stderr": str(exc)}
    except subprocess.TimeoutExpired:
        return {"command": " ".join(cmd), "returncode": 124, "stdout": "", "stderr": "timeout"}


def check_item(check_id: str, status: str, reason: str, *, required: bool = True,
               details: dict | None = None) -> dict:
    return {
        "id": check_id,
        "status": status,
        "required": required,
        "reason": reason,
        "details": details or {},
    }


def _load_policy(path: Path) -> dict:
    import quality_policy
    return quality_policy.load_policy(path)


def _ratio(n, d) -> float:
    return float(n) / float(d) if d else 0.0


def _batch_state(batch: str) -> dict:
    """只读 workflow_state.json，取批次记录。"""
    try:
        state = read_json(BASE / "workflow_state.json")
        batch_data = state.get(batch) if isinstance(state, dict) else None
        return batch_data if isinstance(batch_data, dict) else {}
    except Exception:
        return {}


def _batch_subject(batch: str) -> str:
    return str(_batch_state(batch).get("subject") or "")


def infer_batch_products(batch: str) -> set[str]:
    """轻量产物类型推断（与 gate_check.infer_product_types 同口径）。"""
    data = _batch_state(batch)
    explicit = data.get("product_types")
    if isinstance(explicit, str):
        explicit = [explicit]
    if isinstance(explicit, (list, tuple, set)):
        picked = {str(x).strip() for x in explicit if str(x).strip() in
                  ("question_bank", "prediction_paper", "review_material")}
        if picked:
            return picked

    subject = str(data.get("subject") or "")
    marker = subject + str(data.get("chapter") or "") + str(data.get("exam_type") or "")
    final_dir = BASE / "最终产物" / batch
    final_md = [p.name for p in final_dir.glob("*.md")] if final_dir.exists() else []
    raw_steps = data.get("steps") if isinstance(data.get("steps"), dict) else {}
    types: set[str] = set()
    if "押题" in marker or any("押题" in x for x in final_md):
        types.add("prediction_paper")
    has_json = bool(list(final_dir.glob("ALL_questions_FIXED*.json"))) if final_dir.exists() else False
    if has_json or "AGENT2" in raw_steps:
        types.add("question_bank")
    review_dir = BASE / "复习资料"
    has_review = bool(subject and review_dir.exists()
                      and list(review_dir.rglob(f"{subject}*主复习资料.md")))
    if "AGENT5" in raw_steps or has_review or (data.get("final_review") and not types):
        types.add("review_material")
    return types or {"question_bank"}


def derive_batch_defaults(args) -> None:
    """按 --batch 派生批次级默认路径；显式传参优先，不覆盖用户输入。"""
    batch = args.batch
    final_dir = BASE / "最终产物" / batch
    pilot_dir = BASE / "中间产物" / batch / "pilot"
    candidates = {
        "questions": [final_dir / "ALL_questions_FIXED.json"],
        "learning_value": ([BASE / "reports/validate" / f"learning_value_{batch}_final.json"]
                           if _strict_batch(batch) else
                           [BASE / "reports/validate" / f"learning_value_{batch}.json",
                            BASE / "reports/validate" / f"learning_value_{batch}_final.json"]),
        "kc": [pilot_dir / "kc_registry.json", BASE / "中间产物" / batch / "kc_registry.json"],
        "baseline": [pilot_dir / "baseline_manifest.json",
                     BASE / "中间产物" / batch / "baseline_manifest.json"],
    }
    defaults = {
        "questions": DEFAULT_QUESTIONS,
        "learning_value": DEFAULT_LEARNING_VALUE,
        "kc": DEFAULT_KC,
        "baseline": DEFAULT_BASELINE,
    }
    for attr, paths in candidates.items():
        if str(getattr(args, attr)) != str(defaults[attr]):
            continue
        hit = next((p for p in paths if p.exists()), None)
        # 没有批次专属产物时也落到批次专属路径（缺失），避免误用 batch040 的报告。
        setattr(args, attr, str(hit or paths[0]))

    if _strict_batch(batch) and str(args.keypoints) == str(DEFAULT_KEYPOINTS):
        args.keypoints = str(BASE / "中间产物" / batch / "教师重点_锚定清单.md")
    if _strict_batch(batch) and str(args.blueprint) == str(DEFAULT_BLUEPRINT):
        args.blueprint = str(BASE / "中间产物" / batch / f"出题蓝图_{batch}.md")
    if _strict_batch(batch) and str(args.rubric) == str(DEFAULT_RUBRIC):
        args.rubric = str(pilot_dir / "review_score_rubric.json")
    if _strict_batch(batch) and str(args.subject) == "ent":
        args.subject = _batch_subject(batch) or batch

    # 评分卡同理：默认文件是 batch040 的冻结报告，直接复用会把别批分数算到本批头上
    if str(args.scorecard) == str(DEFAULT_SCORECARD):
        args.scorecard = str(BASE / "reports/validate" / f"review_scorecard_{batch}.json")

    if str(args.review) == str(DEFAULT_REVIEW):
        subject = _batch_subject(batch)
        products = infer_batch_products(batch)
        # 2026-12-18: 先认本批交付副本（最终产物/<batch>/*主复习资料*.md）。
        # 同一科目常有「教学计划版」与「教师重点版」两份，按 subject rglob 排序会误绑旧母本
        # （batch055 实测：绑到 教学计划版，85 卡/32022 字符，评分卡与详情门禁全判错文档）。
        own = sorted(final_dir.glob("*主复习资料*.md")) if final_dir.is_dir() else []
        if own:
            args.review = str(own[0])
        elif "review_material" in products and subject:
            review_dir = BASE / "复习资料"
            # 默认路径已指向本科目教师重点版时保留，避免被同名教学计划版抢占。
            if subject in str(DEFAULT_REVIEW):
                pass
            else:
                hits = sorted(review_dir.rglob(f"{subject}*主复习资料.md")) if review_dir.exists() else []
                # 同一科目可能有历史版本（如 _BPA_ / _v5）：优先标准文件名，其次排除历史版本，最后才退回首个命中
                canonical = [p for p in hits if p.name == f"{subject}教师重点版_主复习资料.md"]
                current = [p for p in hits if "_BPA_" not in p.name]
                pick = canonical or current or hits
                args.review = str(pick[0]) if pick else str(review_dir / f"{subject}_主复习资料.md")
        elif "review_material" not in products or _strict_batch(batch):
            args.review = str(BASE / "复习资料" / "__no_review_product__.md")


def check_required_inputs(args, profile: dict) -> list[dict]:
    """R0 输入完备性：按 profile.required_checks 决定必需项，避免无关输入阻断。"""
    checks = []
    required_checks = set(profile.get("required_checks") or [])
    checks.append(check_item(
        "r0.spec", "PASS" if DEFAULT_SPEC.exists() else "FAIL",
        f"质量管控规范：{DEFAULT_SPEC}" + ("" if DEFAULT_SPEC.exists() else "（缺失）"),
        details={"path": str(DEFAULT_SPEC)},
    ))
    checks.append(check_item(
        "r0.policy", "PASS" if DEFAULT_POLICY.exists() else "FAIL",
        f"质量基准 policy：{DEFAULT_POLICY}" + ("" if DEFAULT_POLICY.exists() else "（缺失）"),
        details={"path": str(DEFAULT_POLICY)},
    ))

    optional = [
        ("baseline", Path(args.baseline), "基线 manifest", "baseline"),
        ("kc", Path(args.kc), "KC 注册表", "kc_registry"),
        ("review", Path(args.review), "复习资料 MD", "scorecard"),
        ("rubric", Path(args.rubric), "人工 rubric", "scorecard"),
        ("keypoints", Path(args.keypoints), "教师重点锚定清单", "keypoint_coverage"),
    ]
    products = infer_batch_products(args.batch)
    for cid, path, label, gate in optional:
        if gate not in required_checks:
            continue
        if gate in ("scorecard", "keypoint_coverage") and "review_material" not in products:
            checks.append(check_item(
                f"r0.{cid}", "SKIP", f"{label}：批次无复习资料产物，不适用", required=False,
                details={"path": str(path)},
            ))
            continue
        checks.append(check_item(
            f"r0.{cid}", "PASS" if path.exists() else "FAIL",
            f"{label}：{path}" + ("" if path.exists() else "（缺失）"),
            details={"path": str(path)},
        ))

    # 试点专属输入：只在 pilot profile 要求
    if "baseline" in required_checks and profile.get("description", "").startswith("试点"):
        for cid, path, label in (
            ("plan", DEFAULT_PLAN, "试点实施计划"),
            ("blueprint", Path(args.blueprint), "出题蓝图"),
        ):
            checks.append(check_item(
                f"r0.{cid}", "PASS" if path.exists() else "FAIL",
                f"{label}：{path}" + ("" if path.exists() else "（缺失）"),
                details={"path": str(path)},
            ))
    return checks


def check_baseline(args) -> dict:
    path = Path(args.baseline)
    if not path.exists():
        return check_item("r1.baseline", "FAIL", f"基线 manifest 缺失：{path}", details={"path": str(path)})
    r = run_cmd([sys.executable, "scripts/pilot_baseline.py", "verify", "--manifest", str(path)])
    return check_item(
        "r1.baseline",
        "PASS" if r["returncode"] == 0 else "FAIL",
        f"基线冻结校验 {'PASS' if r['returncode'] == 0 else 'FAIL'}",
        details=r,
    )


def check_schema(args) -> list[dict]:
    checks = []
    for cid, name in (
        ("r1.kc_schema", "schemas/kc.schema.json"),
        ("r1.score_schema", "schemas/review_score.schema.json"),
    ):
        p = BASE / name
        try:
            read_json(p)
            checks.append(check_item(cid, "PASS", f"{name} JSON 可解析", details={"path": name}))
        except Exception as exc:
            checks.append(check_item(cid, "FAIL", f"{name} 解析失败：{exc}", details={"path": name}))
    return checks


def check_kc_registry(args, profile: dict, mode: str) -> dict:
    kc_path = Path(args.kc)
    if not kc_path.exists():
        return check_item("r2.kc_registry", "FAIL", f"KC 注册表缺失：{kc_path}", details={"path": str(kc_path)})
    r = run_cmd([sys.executable, "scripts/kc_registry.py", "check", "--file", str(kc_path), "--strict"])
    registry = read_json(kc_path)
    map_path = kc_path.with_name("kc_question_map.jsonl")
    qmap = []
    if map_path.exists():
        qmap = [json.loads(x) for x in map_path.read_text(encoding="utf-8").splitlines() if x.strip()]
    cards = registry.get("cards", [])
    provisional = registry.get("provisional", [])
    content_only = sum(1 for c in cards if c.get("status") == "content_only")
    mapped = sum(1 for r0 in qmap if r0.get("primary_kc"))
    kp_ids = {int(k) for c in cards for k in (c.get("keypoints") or [])}
    expected_count = int(registry.get("metadata", {}).get("keypoint_items", 0) or (max(kp_ids) if kp_ids else 0))
    expected_kp = set(range(1, expected_count + 1)) if expected_count else set()
    th = profile["thresholds"]
    issues = []
    status = "PASS"
    if r["returncode"] != 0:
        status = "FAIL"
        issues.append("kc_registry.py check 退出码非 0")
    if mapped != len(qmap) or (qmap and mapped / len(qmap) < th["kc_mapped_ratio"]):
        status = "FAIL"
        issues.append(f"题目主映射 {mapped}/{len(qmap)}")
    if expected_kp and len(kp_ids & expected_kp) < expected_count * th["keypoint_coverage"]:
        status = "FAIL"
        issues.append(f"重点覆盖 {len(kp_ids & expected_kp)}/{expected_count}")
    content_ratio = _ratio(content_only, len(cards))
    if content_ratio > th["content_only_ratio_block"]:
        status = "FAIL"
        issues.append(f"content_only {content_only}/{len(cards)}={content_ratio:.1%} 超过 block 阈值")
    elif content_ratio > th["content_only_ratio_warn"]:
        if status != "FAIL":
            status = "WARN"
        issues.append(f"content_only {content_only}/{len(cards)}={content_ratio:.1%} 超过 warn 阈值")
    provisional_ratio = _ratio(sum(1 for x in qmap if x.get("mapping_method") == "provisional"), len(qmap))
    if provisional_ratio > th["provisional_ratio_max"]:
        status = "FAIL"
        issues.append(f"provisional 题占比 {provisional_ratio:.1%} 超过阈值")
    if mode == "advisory" and status == "FAIL":
        status = "WARN"
        issues.append("advisory 模式：FAIL 降级为 WARN，不阻断")
    return check_item(
        "r2.kc_registry", status,
        "; ".join(issues) or f"映射 {mapped}/{len(qmap)}；重点 {len(kp_ids & expected_kp)}/{expected_count}",
        details={
            "content_only": content_only, "content_only_ratio": round(content_ratio, 4),
            "provisional_kcs": len(provisional), "provisional_ratio": round(provisional_ratio, 4),
            "mapped": mapped, "questions": len(qmap), "command": r,
        },
    )


def _strict_batch(batch: str) -> bool:
    """与 gate_check._is_strict_batch 保持同一判定口径。

    新批次（batch045+）默认 strict；batch044 及以前与非标准批次 ID 保留兼容。
    """
    mode = _batch_state(batch).get("evidence_binding_mode")
    if mode == "strict":
        return True
    match = re.fullmatch(r"batch(\d+)(?:-[A-Za-z0-9]+)?", str(batch or ""))
    if not match:
        return mode not in (None, "legacy")
    if int(match.group(1)) <= 44 and mode in (None, "legacy"):
        return False
    return True


def _input_hash(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _bound_report(path: Path, batch: str, input_path: str, hash_key: str) -> dict:
    data = read_json(path)
    if not isinstance(data, dict) or data.get("batch") != batch or data.get(hash_key) != _input_hash(input_path):
        raise ValueError("报告批次或输入哈希不匹配")
    return data


def check_item_learning_value(args, profile: dict, mode: str) -> dict:
    path = Path(args.learning_value)
    if _strict_batch(args.batch):
        if not path.exists() and Path(args.questions).exists():
            if path.resolve() == Path(args.questions).resolve():
                return check_item("r2.item_learning_value", "FAIL", "报告路径不得覆盖题库")
            with tempfile.TemporaryDirectory() as td:
                fresh = Path(td) / "learning_value.json"
                r = run_cmd([sys.executable, "scripts/check_learning_value.py",
                             "--file", str(args.questions), "--batch", str(args.batch), "--out", str(fresh)])
                if r["returncode"] not in (0, 1) or not fresh.exists():
                    return check_item("r2.item_learning_value", "FAIL", "学习价值报告生成失败", details=r)
                try:
                    data = _bound_report(fresh, args.batch, args.questions, "input_sha256")
                    write_json(path, data)
                except (OSError, ValueError, TypeError) as exc:
                    return check_item("r2.item_learning_value", "FAIL", f"学习价值报告生成无效：{exc}")
        try:
            data = _bound_report(path, args.batch, args.questions, "input_sha256")
        except (OSError, ValueError, TypeError) as exc:
            cmd = [sys.executable, "scripts/check_learning_value.py", "--file", str(args.questions),
                   "--batch", str(args.batch), "--out", str(path)]
            return check_item("r2.item_learning_value", "FAIL", f"学习价值报告缺失或过期：{exc}；重新生成：{subprocess.list2cmdline(cmd)}")
    else:
        data = None
    if not path.exists():
        # 只在显式允许时尝试生成；默认不重跑，避免覆盖报告
        if args.questions and Path(args.questions).exists():
            out = BASE / "reports/validate" / f"learning_value_{args.batch}.json"
            r = run_cmd([sys.executable, "scripts/check_learning_value.py",
                         "--file", str(args.questions), "--batch", str(args.batch), "--out", str(out)])
            if r["returncode"] != 0:
                return check_item("r2.item_learning_value", "FAIL",
                                  "check_learning_value.py 执行失败", details=r)
            path = out
        else:
            return check_item("r2.item_learning_value", "SKIP", f"学习价值报告缺失：{path}", required=False)
    if data is None:
        try:
            data = read_json(path)
        except Exception as exc:
            return check_item("r2.item_learning_value", "FAIL", f"报告解析失败：{exc}", details={"path": str(path)})
    s = data.get("summary", {})
    th = profile["thresholds"]
    fail_count = int(s.get("fail", 0))
    per_option = float(s.get("per_option_coverage", 0))
    mis = float(s.get("misconception_coverage", 0))
    source = float(s.get("source_quote_exact_rate", 0))
    quote = float(s.get("quote_verified_rate", 1.0))
    conflicts = int(s.get("misconception_id_conflicts", 0))
    anchor = float(s.get("anchor_verified_rate", 0))
    issues = []
    status = "PASS"
    if fail_count > 0:
        status = "FAIL"; issues.append(f"FAIL={fail_count}")
    if per_option < 1 or mis < 1:
        status = "FAIL"; issues.append(f"覆盖 per_option={per_option:.1%} misconception={mis:.1%}")
    if source < th["source_quote_exact_min"]:
        status = "FAIL"; issues.append(f"source exact={source:.1%}")
    if quote < float(th.get("quote_verified_min", 0.95)):
        status = "FAIL"; issues.append(f"quote verified={quote:.1%} < {th.get('quote_verified_min', 0.95):.0%}")
    if conflicts > int(th.get("misconception_conflict_max", 0)):
        status = "FAIL"; issues.append(f"misconception ID 冲突={conflicts} > {th.get('misconception_conflict_max', 0)}")
    if anchor < th["anchor_verified_block"]:
        status = "FAIL"; issues.append(f"anchor verified={anchor:.1%} < block")
    elif anchor < th["anchor_verified_warn"]:
        if status != "FAIL": status = "WARN"
        issues.append(f"anchor verified={anchor:.1%} < warn")
    if mode == "advisory" and status == "FAIL":
        status = "WARN"; issues.append("advisory 模式：FAIL 降级为 WARN")
    return check_item(
        "r2.item_learning_value", status,
        "; ".join(issues) or f"PASS；source={source:.1%} anchor={anchor:.1%}",
        details={"path": str(path), "summary": s},
    )


def check_scorecard(args, profile: dict, mode: str) -> dict:
    strict = _strict_batch(args.batch)
    if not Path(args.review).exists():
        if strict and "review_material" in infer_batch_products(args.batch):
            return check_item("r2.scorecard", "FAIL", f"复习资料缺失：{args.review}")
        return check_item("r2.scorecard", "SKIP",
                          f"批次无复习资料产物，评分卡不适用：{args.review}", required=False)
    path = Path(args.scorecard)
    if strict:
        if not path.exists():
            try:
                registry = read_json(Path(args.kc))
                if not registry.get("metadata", {}).get("keypoints_path"):
                    raise ValueError("KC 注册表缺少当前批次 keypoints_path")
                _bound_report(Path(args.learning_value), args.batch, args.questions, "input_sha256")
            except (OSError, ValueError, TypeError, AttributeError) as exc:
                return check_item("r2.scorecard", "FAIL", f"评分卡输入缺失或无效：{exc}")
            cmd = [sys.executable, "scripts/review_scorecard.py", "--subject", args.subject,
                   "--batch", args.batch, "--review", args.review, "--kc", args.kc,
                   "--learning-value", args.learning_value, "--rubric", args.rubric,
                   "--out", str(path), "--md-out", str(path.with_suffix(".md"))]
            return check_item("r2.scorecard", "FAIL", "评分卡缺失；确认所有输入属于当前批次后执行：" + subprocess.list2cmdline(cmd))
        try:
            from review_scorecard import scorecard_inputs
            card = _bound_report(path, args.batch, args.review, "review_sha256")
            registry = read_json(Path(args.kc))
            if not registry.get("metadata", {}).get("keypoints_path"):
                raise ValueError("当前批次 KC 注册表缺少 keypoints_path，禁止沿用旧科目默认值")
            current = scorecard_inputs(Path(args.review), Path(args.rubric), Path(args.kc), Path(args.learning_value))
            if card.get("input_hashes") != current:
                raise ValueError("评分卡依赖输入不匹配")
            _bound_report(Path(args.learning_value), args.batch, args.questions, "input_sha256")
        except (OSError, ValueError, TypeError) as exc:
            return check_item("r2.scorecard", "FAIL", f"评分卡缺失或过期：{exc}")
    else:
        card = None
    if not path.exists():
        r = run_cmd([sys.executable, "scripts/review_scorecard.py",
                     "--subject", args.subject, "--batch", args.batch,
                     "--review", args.review, "--kc", args.kc,
                     "--learning-value", args.learning_value, "--rubric", args.rubric,
                     "--out", str(path), "--md-out", str(path.with_suffix(".md"))])
        if r["returncode"] != 0:
            return check_item("r2.scorecard", "FAIL", "评分卡生成失败", details=r)
    if card is None:
        try:
            card = read_json(path)
        except Exception as exc:
            return check_item("r2.scorecard", "FAIL", f"评分卡解析失败：{exc}", details={"path": str(path)})
    th = profile["thresholds"]
    overall = float(card.get("overall", -1))
    dims = card.get("dimensions") or []
    critical = [d for d in dims if int(d.get("id", 0)) in (2, 3, 8)]
    critical_low = [d for d in critical if float(d.get("score", 0)) < th["critical_dim_min"]]
    threshold = th["scorecard_overall_enforce"] if mode == "enforce" else th["scorecard_overall_advisory"]
    issues = []
    status = "PASS"
    if overall < threshold:
        status = "FAIL" if mode == "enforce" else "WARN"
        issues.append(f"overall={overall:.2f} < {threshold}")
    if critical_low:
        status = "FAIL"
        issues.append("关键维度低于 " + ", ".join(f"{d['id']}:{d['score']}" for d in critical_low))
    if card.get("blocking_issues"):
        status = "FAIL"
        issues.append(f"blocking_issues={len(card['blocking_issues'])}")
    warnings = card.get("warnings") or []
    if warnings and status == "PASS":
        status = "WARN"
    if mode == "advisory" and status == "FAIL":
        status = "WARN"
        issues.append("advisory 模式：FAIL 降级为 WARN")
    return check_item(
        "r2.scorecard", status,
        "; ".join(issues) or f"overall={overall:.2f}；warnings={len(warnings)}",
        details={"path": str(path), "overall": overall, "warnings": warnings,
                 "critical": [{"id": d["id"], "score": d["score"]} for d in critical]},
    )


def _review_detail_result(md: Path, profile_name: str, mode: str, check_id: str) -> dict:
    """运行 HC-26 详细度脚本并归一为 check_item。"""
    # TKC 浓缩版产物按浓缩档判定，否则会用九槽位口径算出 0%（见 docs/教师重点浓缩版_生成规则_v1.0.md）
    if profile_name in ("pilot", "release_teacher_keypoint", "default"):
        try:
            head = Path(md).read_text(encoding="utf-8", errors="replace")[:3000]
        except Exception:
            head = ""
        if "教师重点浓缩版" in head or "TKC" in head:
            profile_name = "release_teacher_keypoint_condensed"
    with tempfile.TemporaryDirectory() as td:
        fresh = Path(td) / "review_detail.json"
        cmd = [sys.executable, "scripts/check_review_detail.py",
               "--md", str(md), "--mode", "auto", "--profile", profile_name,
               "--json-out", str(fresh), "--quiet"]
        if mode == "advisory":
            cmd.append("--advisory")
        r = run_cmd(cmd)
        if r["returncode"] not in (0, 1):
            return check_item(check_id, "FAIL", "详细度检查执行失败", details=r)
        try:
            data = read_json(fresh)
        except Exception as exc:
            return check_item(check_id, "FAIL",
                              f"详细度报告解析失败：{exc}", details=r)
    s = data.get("summary", {})
    status = str(s.get("status") or "FAIL")
    if r["returncode"] == 1 and status != "FAIL":
        return check_item(check_id, "FAIL", "详细度检查退出码与报告不一致", details=r)
    if status == "SKIP":
        return check_item(check_id, "FAIL",
                          str((data.get("warnings") or ["未解析到考点卡"])[0]),
                          details={"summary": s, "command": r})
    issues = list(data.get("blocking") or [])
    if status == "FAIL" and mode == "advisory":
        status = "WARN"
        issues.append("advisory 模式：FAIL 降级为 WARN")
    reason = "; ".join(issues) or (
        f"详细度 {s.get('overall')}；核心槽位 {s.get('core_slot_ratio')}；"
        f"卡片达标 {s.get('card_pass_ratio')}"
    )
    return check_item(
        check_id, status, reason,
        details={"mode": data.get("mode"), "summary": s,
                 "command": r},
    )


def check_review_detail(args, profile: dict, mode: str) -> dict:
    """HC-26 复习资料详细度：九槽位/模块块/自测答案/课程安排八块。"""
    md = Path(args.review)
    if not md.exists():
        if "review_material" in infer_batch_products(args.batch):
            return check_item("r2.review_detail", "FAIL", f"复习资料缺失：{args.review}")
        return check_item("r2.review_detail", "SKIP",
                          f"批次无复习资料产物，详细度检查不适用：{args.review}", required=False)
    return _review_detail_result(md, args.profile, mode, "r2.review_detail")


def check_review_detail_obsidian(args, profile: dict, mode: str) -> dict:
    """HC-26 对 Obsidian 交付件复检：用户实际打开的那份也必须达标。"""
    subject = _batch_subject(args.batch)
    candidates = [
        BASE / "Obsidian产物" / "教师重点浓缩版" / f"{subject}_教师重点浓缩版_主复习资料.md",
        BASE / "Obsidian产物" / "教师重点蓝图版" / f"{subject}_教师重点蓝图版_主复习资料.md",
    ]
    path = next((p for p in candidates if p.exists()), candidates[-1])
    if not subject or not path.exists():
        return check_item("r2.review_detail_obsidian", "SKIP",
                          f"无 Obsidian 教师重点交付件：{path}", required=False)
    return _review_detail_result(path, args.profile, mode, "r2.review_detail_obsidian")


def check_source_concepts(args) -> dict:
    """HC-27 生成期概念标注门禁：按批次号判定，旧批次 SKIP。"""
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "source_concepts.json"
        r = run_cmd([sys.executable, "scripts/check_source_concepts.py",
                     "--file", str(args.questions), "--batch", str(args.batch), "--out", str(out)])
        code = r["returncode"]
        if code not in (0, 1, 2):
            return check_item("r2.source_concepts", "FAIL", f"HC-27 执行失败：退出码 {code}", details=r)
        try:
            d = read_json(out)
            current_hash = hashlib.sha256(Path(args.questions).read_bytes()).hexdigest()
            expected = {0: ("PASS", "WARN"), 1: ("FAIL",), 2: ("SKIP",)}
            if (d.get("input_sha256") != current_hash or d.get("batch") != args.batch
                    or d.get("status") not in expected[code]):
                raise ValueError("报告状态、批次或输入哈希不匹配")
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            return check_item("r2.source_concepts", "FAIL", f"HC-27 报告无效：{exc}", details=r)
    status = d["status"]
    detail = str(d.get("reason") or (f"{status}：2.1 题 {d.get('checked')}/{d.get('total')}；"
                  f"A2+ 双概念率 {d.get('multi_type_rate')}；"
                  f"{'; '.join((d.get('fails') or [])[:3])}"))
    return check_item("r2.source_concepts", status, f"HC-27 {detail}",
                      required=(status != "SKIP"), details={**r, "report": d})


def _batch_concept_labels(args) -> Path | None:
    """按本批学科重算 Q 矩阵标注。

    全局 question_bank/concept_labels.jsonl 只含曾跑过标注器的学科；一旦本批学科不在其中，
    C3（每题有主概念）/C4（多标签率）会拿别科的题去判本批，结论与本批无关。
    这里用本批的 kc_registry + 题库重新标注一份，只让门禁看本批的题。
    """
    out = BASE / "reports/validate" / f"concept_labels_{args.batch}.jsonl"
    cmd = [sys.executable, "scripts/label_concepts.py",
           "--subject", str(args.subject), "--out", str(out),
           "--report", str(BASE / "reports/validate" / f"concept_label_report_{args.batch}.json"),
           "--queue", str(BASE / "reports/validate" / f"concept_label_queue_{args.batch}.csv")]
    r = run_cmd(cmd)
    if r["returncode"] == 0 and out.exists() and out.stat().st_size > 0:
        return out
    return None


def check_concept_graph(args, profile: dict, mode: str) -> dict:
    """概念图门禁（可选）：profile.required_checks 含 concept_graph 才触发。"""
    graph_path = BASE / "question_bank/concept_graph.json"
    if not graph_path.exists():
        return check_item("r2.concept_graph", "SKIP",
                          "未建概念图（先跑 scripts/build_concept_graph.py）", required=False)
    out = BASE / "reports/validate" / f"concept_graph_check_{args.batch}_{args.stage}.json"
    cmd = [sys.executable, "scripts/check_concept_graph.py", "--out", str(out)]
    labels = _batch_concept_labels(args)
    if labels:
        cmd += ["--labels", str(labels)]
    try:
        subjects = {str(n.get("subject", "")).lower(): n.get("subject")
                    for n in read_json(graph_path).get("nodes") or []}
        subj = subjects.get(str(args.subject).lower())
        if subj:
            cmd += ["--subject", str(subj)]
            out = BASE / "reports/validate" / f"concept_graph_check_{args.batch}_{args.stage}_{args.subject}.json"
            cmd += ["--out", str(out)]
    except Exception:
        pass
    with tempfile.TemporaryDirectory() as td:
        fresh = Path(td) / "concept_graph.json"
        cmd += ["--out", str(fresh)]
        r = run_cmd(cmd)
        if r["returncode"] not in (0, 1):
            return check_item("r2.concept_graph", "FAIL", "门禁执行失败", details=r)
        try:
            s = read_json(fresh)
        except Exception:
            return check_item("r2.concept_graph", "FAIL", "门禁报告不可读", details=r)
    status = str(s.get("status") or "FAIL")
    if r["returncode"] == 1 and status != "FAIL":
        return check_item("r2.concept_graph", "FAIL", "门禁退出码与报告不一致", details=r)
    fails = [c["id"] for c in s.get("checks") or [] if c["status"] == "FAIL"]
    warns = [c["id"] for c in s.get("checks") or [] if c["status"] == "WARN"]
    if mode == "advisory" and status == "FAIL":
        status = "WARN"
        fails = [f"{x}(advisory)" for x in fails]
    stats = s.get("stats") or {}
    return check_item(
        "r2.concept_graph", status,
        f"节点 {stats.get('nodes')}；边 {stats.get('edges')}；"
        f"多标签率 {stats.get('multi_label_rate_A2plus')}；FAIL {fails}；WARN {warns}",
        details=r)


def check_review_items(args, profile: dict, mode: str) -> dict:
    """D3 复习卡片/Anki/HTML 的轻量验收；未生成则 SKIP，不阻断其他批次。"""
    base = Path(args.kc).parent
    items_path = base / "review_items.jsonl"
    if not items_path.exists():
        return check_item("r2.review_items", "SKIP", "未生成 review_items.jsonl（D3 未在范围内）", required=False)
    items = [json.loads(x) for x in items_path.read_text(encoding="utf-8").splitlines() if x.strip()]
    total = len(items)
    kp = sum(1 for x in items if x.get("type") in ("cloze", "keypoint_recall"))
    recall = sum(1 for x in items if x.get("type") == "recall")
    th = profile["thresholds"]
    min_total = int(th.get("review_items_min_total", 190))
    min_kp = int(th.get("review_keypoint_min", 125))
    issues = []
    status = "PASS"
    if total < min_total:
        status = "FAIL"; issues.append(f"卡片 {total} < {min_total}")
    if kp < min_kp:
        status = "FAIL"; issues.append(f"重点卡 {kp} < {min_kp}")
    for name, path in (
        ("answer_reconciliation.md", base / "answer_reconciliation.md"),
        ("anki CSV", base / "anki_ent_pilot.csv"),
        ("pilot_review.html", base / "pilot_review.html"),
    ):
        if not path.exists():
            if status == "PASS": status = "WARN"
            issues.append(f"{name} 缺失")
    if mode == "advisory" and status == "FAIL":
        status = "WARN"; issues.append("advisory 模式：FAIL 降级为 WARN")
    return check_item(
        "r2.review_items", status,
        "; ".join(issues) or f"卡片 {total}（keypoint {kp} / recall {recall}）",
        required=False,
        details={"total": total, "keypoint": kp, "recall": recall, "path": str(items_path)},
    )


def check_produce_rules(args) -> dict:
    r = run_cmd([sys.executable, "scripts/verify_produce_rules.py"])
    return check_item("r3.produce_rules", "PASS" if r["returncode"] == 0 else "FAIL",
                      "产物形态门禁 " + ("PASS" if r["returncode"] == 0 else "FAIL"), details=r)


def check_site_freshness(args) -> dict:
    r = run_cmd([sys.executable, "scripts/check_site_freshness.py", "--offline"])
    return check_item("r3.site_freshness", "PASS" if r["returncode"] == 0 else "FAIL",
                      "站点一致性 " + ("PASS" if r["returncode"] == 0 else "FAIL"), details=r)


def check_site_links(args) -> dict:
    r = run_cmd(["node", "scripts/check_site_links.mjs", "index.html"])
    if r["returncode"] == 127:
        return check_item("r3.site_links", "SKIP", "node 不可用，链接门禁跳过", required=False, details=r)
    return check_item("r3.site_links", "PASS" if r["returncode"] == 0 else "FAIL",
                      "站点链接 " + ("PASS" if r["returncode"] == 0 else "FAIL"), details=r)


def check_keypoint_coverage(args) -> dict:
    kp = Path(args.keypoints)
    md = Path(args.review)
    if not kp.exists() or not md.exists():
        return check_item("r3.keypoint_coverage", "SKIP",
                          f"教师重点或复习资料缺失，跳过：{kp} / {md}", required=False)
    r = run_cmd([sys.executable, "scripts/check_keypoint_coverage.py",
                 "--keypoints", str(kp), "--md", str(md)])
    return check_item("r3.keypoint_coverage", "PASS" if r["returncode"] == 0 else "FAIL",
                      "教师重点覆盖 " + ("PASS" if r["returncode"] == 0 else "FAIL"), details=r)


def check_adaptive_coverage(args, profile: dict) -> dict:
    keypoints = Path(args.keypoints)
    review = Path(args.review)
    sources = [Path(p) for p in (args.source_text or [])]
    if not keypoints.exists() or not review.exists():
        return check_item("r3.adaptive_coverage", "FAIL", "自适应覆盖输入缺失", details={
            "keypoints": str(keypoints), "review": str(review),
        })
    if len(sources) != 1 or not sources[0].exists():
        return check_item("r3.adaptive_coverage", "FAIL", "自适应教师原文来源必须恰有一个且可读取",
                          details={"sources": [str(p) for p in sources]})
    command = [sys.executable, "scripts/check_keypoint_coverage.py",
               "--keypoints", str(keypoints), "--md", str(review),
               "--source-text", str(sources[0]), "--adaptive", "--json"]
    result = run_cmd(command)
    if result["returncode"] != 0:
        return check_item("r3.adaptive_coverage", "FAIL", "自适应覆盖命令未通过；预检 FAIL 不得视为通过",
                          details={"command": result, "sources": [str(sources[0])]})
    try:
        report = _json_from_command_stdout(result["stdout"])
        if report.get("verdict") != "PASS":
            raise ValueError("coverage verdict 不是 PASS")
        if report.get("errors") or report.get("partial_facts"):
            raise ValueError("coverage 报告含错误或未覆盖事实")
    except (ValueError, json.JSONDecodeError) as exc:
        return check_item("r3.adaptive_coverage", "FAIL", f"自适应覆盖报告不可验证：{exc}",
                          details={"command": result})
    return check_item("r3.adaptive_coverage", "PASS", "自适应覆盖命令及原文来源核验通过",
                      details={"command": result, "report": report,
                               "source": str(sources[0]),
                               "source_sha256": _input_hash(str(sources[0]))})


def check_adaptive_manual_review(args) -> dict:
    evidence_path = Path(args.human_review)
    if not evidence_path.exists():
        return check_item("r3.adaptive_manual_review", "FAIL", "人工审核证据缺失",
                          details={"path": str(evidence_path)})
    try:
        evidence = read_json(evidence_path)
        expected = {
            "batch": args.batch,
            "review_sha256": _input_hash(args.review),
            "keypoints_sha256": _input_hash(args.keypoints),
        }
        for key, value in expected.items():
            if evidence.get(key) != value:
                raise ValueError(f"{key} 不匹配")
        required = ("status", "reviewer", "decision", "evidence", "reviewed_at")
        if any(not _nonempty_text(evidence.get(key)) for key in required):
            raise ValueError("人工审核字段缺失或为空")
        if evidence["status"] != ADAPTIVE_REVIEW_STATUS or evidence["decision"] != "PASS":
            raise ValueError("人工审核未完成或未通过")
        sources = evidence.get("source_paths")
        source_hashes = evidence.get("source_sha256")
        expected_sources = [str(Path(p).resolve()) for p in (args.source_text or [])]
        actual_sources = [str(Path(p).resolve()) for p in sources] if isinstance(sources, list) else []
        if actual_sources != expected_sources:
            raise ValueError("人工审核原文来源与实际覆盖命令来源不匹配")
        if not isinstance(sources, list) or not sources or not isinstance(source_hashes, dict):
            raise ValueError("原文来源证据缺失")
        if any(not _nonempty_text(p) for p in sources):
            raise ValueError("原文来源路径为空")
        for source in sources:
            if source_hashes.get(source) != _input_hash(source):
                raise ValueError(f"原文来源哈希不匹配：{source}")
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        return check_item("r3.adaptive_manual_review", "FAIL", f"人工审核证据不可验证：{exc}",
                          details={"path": str(evidence_path)})
    return check_item("r3.adaptive_manual_review", "PASS", "人工审核证据已完成并与当前批次/资料绑定",
                      details={"path": str(evidence_path), "reviewer": evidence["reviewer"]})


def check_tests(args) -> dict:
    r = run_cmd([sys.executable, "scripts/run_tests.py"], timeout=600)
    return check_item("r2.tests", "PASS" if r["returncode"] == 0 else "FAIL",
                      "全量回归 " + ("PASS" if r["returncode"] == 0 else "FAIL"), details=r)


def build_stage_checks(args, profile: dict, mode: str) -> list[dict]:
    """按 profile.required_checks 组装阶段检查，未声明的门禁不误触发。"""
    req = set(profile.get("required_checks") or [])
    checks: list[dict] = []
    stage = args.stage

    if "baseline" in req:
        checks.append(check_baseline(args))
    if stage == "r1":
        checks += check_schema(args)
        if "kc_registry" in req:
            checks.append(check_kc_registry(args, profile, mode))
        return checks

    if "kc_registry" in req:
        checks.append(check_kc_registry(args, profile, mode))
    if "item_learning_value" in req:
        checks.append(check_item_learning_value(args, profile, mode))
    if "scorecard" in req:
        checks.append(check_scorecard(args, profile, mode))
    if "review_detail" in req:
        checks.append(check_review_detail(args, profile, mode))
        if "review_material" in infer_batch_products(args.batch):
            checks.append(check_review_detail_obsidian(args, profile, mode))
    if ("question_bank" in infer_batch_products(args.batch)
            and ("source_concepts" in req or (stage == "r3" and args.profile.startswith("release_")))):
        checks.append(check_source_concepts(args))
    if "concept_graph" in req:
        checks.append(check_concept_graph(args, profile, mode))
    checks.append(check_review_items(args, profile, mode))

    if stage == "r3":
        if "adaptive_coverage" in req:
            checks.append(check_adaptive_coverage(args, profile))
        if "adaptive_manual_review" in req:
            checks.append(check_adaptive_manual_review(args))
        if "produce_rules" in req:
            checks.append(check_produce_rules(args))
        if "site_freshness" in req:
            checks.append(check_site_freshness(args))
        if "site_links" in req:
            checks.append(check_site_links(args))
        if "keypoint_coverage" in req:
            checks.append(check_keypoint_coverage(args))

    if args.with_tests:
        checks.append(check_tests(args))
    return checks


def check_post_release(args) -> list[dict]:
    checks = []
    if args.commit:
        r = run_cmd([sys.executable, "scripts/check_site_freshness.py",
                     "--expect-commit", args.commit])
        checks.append(check_item("r4.site_freshness", "PASS" if r["returncode"] == 0 else "FAIL",
                                 "线上最新性校验 " + ("PASS" if r["returncode"] == 0 else "FAIL"), details=r))
    else:
        checks.append(check_item("r4.site_freshness", "SKIP", "未提供 --commit，跳过线上最新性校验", required=False))
    analysis = list((BASE / "reports/validate").glob("pilot_analysis*.md"))
    checks.append(check_item("r4.learning_outcome", "PASS" if analysis else "SKIP",
                             "学习结果报告：" + (", ".join(p.name for p in analysis) if analysis else "未生成"),
                             required=bool(analysis)))
    return checks


def aggregate(checks: list[dict], mode: str) -> tuple[str, list[str], list[str]]:
    blocking = [c["reason"] for c in checks if c["status"] == "FAIL" and c.get("required", True)]
    # SKIP 只有发生在必需项上才是覆盖缺口；非必需项（如本批未产出的 D3/D8 产物）不适用，
    # 不能因为它们把整个门禁降成 WARN——否则纯复习资料批次永远拿不到回执。
    warnings = [c["reason"] for c in checks
                if c["status"] == "WARN" or (c["status"] == "SKIP" and c.get("required", True))]
    skipped = [c["reason"] for c in checks if c["status"] == "SKIP" and not c.get("required", True)]
    if mode == "enforce" and blocking:
        return "BLOCKED", blocking, warnings
    if warnings or any(c["status"] == "FAIL" for c in checks):
        return "WARN", [], warnings
    return "PASS", [], warnings


def render_md(report: dict) -> str:
    lines = [
        "# 全流程质量门禁报告",
        "",
        f"> 批次：{report['batch']} ｜ 阶段：{report['stage']} ｜ Profile：{report['profile']} ｜ 模式：{report['mode']}",
        f"> 结论：**{report['status']}** ｜ 时间：{report['generated_at']}",
        "",
        "## 检查项",
        "",
        "| 检查 | 状态 | 必需 | 说明 |",
        "|---|---|---|---|",
    ]
    for c in report["checks"]:
        lines.append(f"| {c['id']} | {c['status']} | {'是' if c.get('required', True) else '否'} | {c['reason']} |")
    lines += ["", "## 阻断项", ""]
    lines += [f"- {x}" for x in report.get("blocking") or []] or ["无。"]
    lines += ["", "## 警告/跳过", ""]
    lines += [f"- {x}" for x in report.get("warnings") or []] or ["无。"]
    lines += [
        "",
        "## 说明",
        "",
        "- 本报告由 `scripts/quality_gate.py` 生成，只读源产物与既有报告；不修改源题库/源复习资料/workflow_state。",
        "- SKIP 不代表 PASS；enforce 模式下 required FAIL 会阻断发布。",
        "- 人工审核证据仅用于校验字段、范围与输入哈希，不认证审核人员身份或授权资格。",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    _configure_stdio()
    ap = argparse.ArgumentParser(description="R0–R4 全流程质量门禁（HC-25）")
    ap.add_argument("--stage", required=True, choices=["r0", "r1", "r2", "r3", "r4"])
    ap.add_argument("--batch", default="batch040")
    ap.add_argument("--subject", default="ent")
    ap.add_argument("--profile", default="")
    ap.add_argument("--mode", choices=["advisory", "enforce"], default="advisory")
    ap.add_argument("--review", default=str(DEFAULT_REVIEW))
    ap.add_argument("--kc", default=str(DEFAULT_KC))
    ap.add_argument("--baseline", default=str(DEFAULT_BASELINE))
    ap.add_argument("--questions", default=str(DEFAULT_QUESTIONS))
    ap.add_argument("--learning-value", default=str(DEFAULT_LEARNING_VALUE))
    ap.add_argument("--scorecard", default=str(DEFAULT_SCORECARD))
    ap.add_argument("--rubric", default=str(DEFAULT_RUBRIC))
    ap.add_argument("--keypoints", default=str(DEFAULT_KEYPOINTS))
    ap.add_argument("--source-text", action="append", default=[])
    ap.add_argument("--human-review", default="")
    ap.add_argument("--blueprint", default=str(DEFAULT_BLUEPRINT))
    ap.add_argument("--policy", default=str(DEFAULT_POLICY))
    ap.add_argument("--commit", default="")
    ap.add_argument("--with-tests", action="store_true")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    requested_mode = args.mode

    if args.profile == "release_adaptive" and (args.stage != "r3" or requested_mode != "enforce"):
        print("[FAIL] release_adaptive 只允许 R3 enforce", file=sys.stderr)
        return 2
    if args.stage == "r3":
        args.mode = "enforce"
    profile_name = args.profile or ("release_teacher_keypoint" if args.stage == "r3" else "pilot")
    if args.stage == "r3" and not profile_name.startswith("release_"):
        print("[FAIL] R3 必须使用 release profile", file=sys.stderr)
        return 2
    args.profile = profile_name
    try:
        policy = _load_policy(Path(args.policy))
        profile = policy["profiles"][profile_name]
        if profile_name == "release_adaptive":
            required = set(profile.get("required_checks") or [])
            if not ADAPTIVE_REQUIRED_CHECKS <= required:
                raise ValueError("release_adaptive 必须包含 adaptive_coverage 和 adaptive_manual_review")
    except Exception as exc:
        print(f"[FAIL] 质量基准加载失败：{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

    derive_batch_defaults(args)

    input_hashes = _hash_inputs(args)
    output_path = Path(args.out) if args.out else (
        BASE / "reports/gate" / f"quality_gate_{args.batch}_{args.stage}_{datetime.now().strftime('%Y%m%dT%H%M%S')}.json"
    )
    output_error = _validate_output_paths(args, output_path)
    if output_error:
        print(f"[FAIL] {output_error}", file=sys.stderr)
        return 2

    checks: list[dict] = []
    if args.stage == "r0":
        checks += check_required_inputs(args, profile)
    elif args.stage == "r4":
        checks += check_post_release(args)
    else:
        checks += build_stage_checks(args, profile, args.mode)

    status, blocking, warnings = aggregate(checks, args.mode)
    unchanged, final_input_hashes = _inputs_unchanged(args, input_hashes)
    if not unchanged:
        status = "BLOCKED"
        blocking.append("门禁执行前后输入文件哈希发生变化，阻断发布")
    now = datetime.now()
    out = output_path
    report = {
        "schema_version": 1,
        "batch": args.batch,
        "stage": args.stage,
        "profile": profile_name,
        "mode": args.mode,
        "generated_at": now.isoformat(timespec="seconds"),
        "status": status,
        "checks": checks,
        "blocking": blocking,
        "warnings": warnings,
        "policy_version": policy.get("policy_version"),
        "input_sha256": input_hashes,
        "input_sha256_after": final_input_hashes,
    }
    write_json(out, report)
    md = out.with_suffix(".md")
    write_text(md, render_md(report))
    print(f"=== 质量门禁 {args.stage.upper()} / {profile_name} / {args.mode} ===")
    for c in checks:
        print(f"  [{c['status']}] {c['id']}: {c['reason']}")
    print(f"=== 结论: {status} ===")
    print(f"  JSON: {out}")
    print(f"  MD  : {md}")
    return 0 if status != "BLOCKED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
