# -*- coding: utf-8 -*-
"""题库合规自检（防复发）：把「说过要按比例」变成可以机械判定的四条检查。

1) 题型分布 == workflow_state.type_distribution（题量配比是否真的按卷面比例）
2) 选项位置 X1 / 多选组合 X7 / 答案周期性 X10（复用 scripts/shuffle_option_positions.py 的口径）
3) 判断题真值比例 30%–70%（防止「全对」）
4) 多选/案例正确项个数 2/3/4 均有，且任一档不超过 50%

用法：
    python scripts/check_bank_conformance.py --file 中间产物/batchNNN/ALL_questions.json [--batch batchNNN] [--json out.json]
退出码 0 = 全过；1 = 有违例；2 = 参数/环境错误。
"""
import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
SINGLE = ("A1", "A2")
MULTI = ("X", "案例")


def load_bank(p):
    data = json.loads(Path(p).read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise SystemExit(f"{p} 不是题库 JSON（顶层须为数组）")
    return data


def expected_distribution(batch):
    if not batch:
        return None, None
    ws = json.loads((BASE / "workflow_state.json").read_text(encoding="utf-8"))
    entry = ws.get(batch) or {}
    return entry.get("type_distribution"), ws


def check_type_distribution(items, expected):
    actual = Counter(q.get("type") for q in items)
    issues = []
    if not expected:
        return {"status": "SKIP", "actual": dict(actual), "issues": ["未指定 batch，跳过配比检查"]}, issues
    for t, n in expected.items():
        if actual.get(t, 0) != n:
            issues.append(f"{t} 实际 {actual.get(t, 0)} / 目标 {n}")
    extra = [t for t in actual if t not in expected]
    if extra:
        issues.append(f"出现计划外题型 {extra}")
    return {"status": "PASS" if not issues else "FAIL", "actual": dict(actual), "expected": expected}, issues


def check_positions(p):
    cp = subprocess.run([sys.executable, str(BASE / "scripts" / "shuffle_option_positions.py"),
                         "--file", str(p), "--check"], capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    out = (cp.stdout or "") + (cp.stderr or "")
    line = [ln for ln in out.splitlines() if "X1=" in ln]
    return {"status": "PASS" if cp.returncode == 0 else "FAIL",
            "detail": line[-1].strip() if line else out.strip()[-300:]}, cp.returncode


def check_judge_truth(items):
    judges = [q for q in items if q.get("type") == "判断"]
    if not judges:
        return {"status": "SKIP", "issues": []}, []
    # 判断题固定两选项：A=正确 / B=错误
    truth = Counter(q.get("answer") for q in judges)
    n = len(judges)
    share = truth.get("A", 0) / n
    ok = 0.30 <= share <= 0.70
    issues = [] if ok else [f"判断题「正确」占 {share:.0%}（应在 30%–70%）"]
    return {"status": "PASS" if ok else "FAIL", "n": n, "true": truth.get("A", 0),
            "false": truth.get("B", 0), "true_share": round(share, 3)}, issues


def check_multi_counts(items):
    multi = [q for q in items if q.get("type") in MULTI]
    if not multi:
        return {"status": "SKIP", "issues": []}, []
    counts = Counter(len(q.get("answer") or "") for q in multi)
    issues = []
    for k in (2, 3, 4):
        if counts.get(k, 0) == 0:
            issues.append(f"正确项个数 {k} 的题一道都没有")
    top = counts.most_common(1)[0] if counts else (0, 0)
    if multi and top[1] / len(multi) > 0.5:
        issues.append(f"正确项个数恒为 {top[0]} 的题占 {top[1] / len(multi):.0%}（上限 50%）")
    return {"status": "PASS" if not issues else "FAIL", "n": len(multi),
            "count_dist": dict(counts), "issues": issues}, issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", "-f", required=True)
    ap.add_argument("--batch", "-b", default=None)
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    items = load_bank(a.file)
    expected, _ = expected_distribution(a.batch)
    res = {}
    allissues = []
    r, iss = check_type_distribution(items, expected)
    res["type_distribution"] = r
    allissues += iss
    r, rc = check_positions(a.file)
    res["option_positions"] = r
    if rc != 0:
        allissues.append("选项位置/组合分布未通过：" + r["detail"])
    for name, fn in (("judge_truth", check_judge_truth), ("multi_counts", check_multi_counts)):
        r, iss = fn(items)
        res[name] = r
        allissues += iss
    res["total"] = len(items)
    res["status"] = "PASS" if not allissues else "FAIL"
    res["issues"] = allissues
    print(json.dumps(res, ensure_ascii=False, indent=1))
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if not allissues else 1


if __name__ == "__main__":
    raise SystemExit(main())
