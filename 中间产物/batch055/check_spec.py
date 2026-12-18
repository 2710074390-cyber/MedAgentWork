# -*- coding: utf-8 -*-
"""单模块 spec 自检：锚点命中/页码一致/逐项 why/validate R1–R13。

用法:
  python check_spec.py m03        # 构建该模块并跑校验
  python check_spec.py ky         # 校验考研真题精选 spec_ky
退出码 0 = 该模块可在总库里通过；1 = 有问题。
"""
from __future__ import annotations

import collections
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(BASE))

import build_bank  # noqa: E402
import anchor  # noqa: E402


def _opt_count(it) -> int:
    """判断题 spec 里 opts 可留空，build_bank 会合成 ["正确","错误"]，按 2 计。"""
    return 2 if it["t"] == "判断" else len(it["opts"])


def _anchor_checks(items) -> list[str]:
    bad = []
    for k, it in enumerate(items, 1):
        pg, _ = anchor.find(it["q"], it["p"])
        if pg is None:
            bad.append(f"#{k} 锚点未命中 P{it['p']}: {it['q'][:36]}")
        elif pg != it["p"]:
            bad.append(f"#{k} 页码不符 标注P{it['p']} 实际P{pg}: {it['q'][:36]}")
        if len(it["why"]) != _opt_count(it):
            bad.append(f"#{k} why 条数 {len(it['why'])} != 选项 {_opt_count(it)}")
        for j, w in enumerate(it["why"]):
            if len(w) < 20:
                bad.append(f"#{k} 选项{'ABCDE'[j]} why 仅 {len(w)} 字")
    return bad


def _run_validate(tmp: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "scripts.validate", "--file", str(tmp),
                           "--no-report"], cwd=str(BASE), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


def _run_learning_value(tmp: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "scripts.check_learning_value", "--file", str(tmp)],
                          cwd=str(BASE), capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def _print_tail(cp: subprocess.CompletedProcess, n: int = 40) -> None:
    tail = (cp.stdout or "") + (cp.stderr or "")
    lines = [ln for ln in tail.splitlines() if ln.strip()]
    print("\n".join(lines[-n:]))


def run_m(m: int) -> int:
    import importlib
    mod = importlib.import_module(f"specs.spec_m{m:02d}")
    items = mod.ITEMS
    print(f"== spec_m{m:02d}: {len(items)} 道 ==")
    print("题型:", dict(collections.Counter(x["t"] for x in items)))
    print("Bloom:", dict(collections.Counter(x["b"] for x in items)))
    print("难度:", dict(collections.Counter(x["d"] for x in items)))

    bad = _anchor_checks(items)
    if bad:
        print("\n[锚点/逐项问题]")
        for b in bad:
            print(" ", b)

    build_bank.build([m], out_name=f"_tmp_m{m:02d}.json")
    tmp = HERE / f"_tmp_m{m:02d}.json"
    cp = _run_validate(tmp)
    print("\n[validate 输出尾部]")
    _print_tail(cp)
    ok = cp.returncode == 0 and not bad
    print(f"\n结论: {'PASS' if ok else 'FAIL'}（validate exit={cp.returncode}）")
    tmp.unlink(missing_ok=True)
    return 0 if ok else 1


def run_ky() -> int:
    import importlib
    mod = importlib.import_module("specs.spec_ky")
    items = mod.ITEMS
    print(f"== spec_ky: {len(items)} 道 ==")
    print("题型:", dict(collections.Counter(x["t"] for x in items)))
    print("Bloom:", dict(collections.Counter(x["b"] for x in items)))
    print("难度:", dict(collections.Counter(x["d"] for x in items)))

    # 逐项 why 条数/长度为硬门禁；锚点页码以教材 R16 实证为准，弱关键词页码仅提示
    hard_bad, warns = [], []
    for k, it in enumerate(items, 1):
        pg, _ = anchor.find(it["q"], it["p"])
        if pg is None:
            warns.append(f"#{k} 锚点未命中 P{it['p']}: {it['q'][:36]}")
        elif pg != it["p"]:
            warns.append(f"#{k} 页码提示 标注P{it['p']} 实际P{pg}: {it['q'][:36]}")
        if len(it["why"]) != _opt_count(it):
            hard_bad.append(f"#{k} why 条数 {len(it['why'])} != 选项 {_opt_count(it)}")
        for j, w in enumerate(it["why"]):
            if len(w) < 20:
                hard_bad.append(f"#{k} 选项{'ABCDE'[j]} why 仅 {len(w)} 字")
    if warns:
        print("\n[锚点提示（R16 实证为准，不阻断）]")
        for b in warns:
            print(" ", b)
    if hard_bad:
        print("\n[逐项硬问题]")
        for b in hard_bad:
            print(" ", b)

    # 构建全量后只保留 spec_ky 自身 66 题（m01/m02 内嵌真题归各自 spec）
    build_bank.build(None, out_name="_tmp_ky.json")
    tmp = HERE / "_tmp_ky.json"
    bank = json.loads(tmp.read_text(encoding="utf-8"))
    stems = {it["stem"] for it in items}
    ky_bank = [q for q in bank if q["stem"] in stems]
    tmp.write_text(json.dumps(ky_bank, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n[校验对象: {len(ky_bank)} 道 spec_ky 真题]")

    cp = _run_validate(tmp)
    print("\n[validate 输出尾部]")
    _print_tail(cp)

    lv = _run_learning_value(tmp)
    print("\n[learning_value 输出尾部]")
    _print_tail(lv, 30)

    ok = cp.returncode == 0 and lv.returncode == 0 and not hard_bad
    print(f"\n结论: {'PASS' if ok else 'FAIL'}（validate exit={cp.returncode}，LV exit={lv.returncode}）")
    tmp.unlink(missing_ok=True)
    return 0 if ok else 1


if __name__ == "__main__":
    arg = sys.argv[1].lower() if len(sys.argv) > 1 else ""
    if arg == "ky":
        raise SystemExit(run_ky())
    if arg.startswith("m"):
        raise SystemExit(run_m(int(arg.replace("m", ""))))
    print(__doc__)
    raise SystemExit(2)
