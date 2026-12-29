# -*- coding: utf-8 -*-
"""一行命令检查指定模块的原创题源：python check_mod.py 5 6 ..."""
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT_DIR = Path(__file__).resolve().parents[3]
import sys as _sys
if str(ROOT_DIR) not in _sys.path: _sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "scripts"))

import opt_tool
import spec_audit
import check_learning_value as clv
from q_common import build_item_from_spec
from validate.rules_structural import _extract_stem_keywords


def check_module(m: int, verbose=True):
    specs = opt_tool.load_specs(m)
    cnt = Counter(("CASE" if sp.get("case_id") else sp["t"]) for sp in specs)
    se = spec_audit.audit_specs(specs)
    items = []
    build_errs = []
    for i, sp in enumerate(specs):
        try:
            it = build_item_from_spec(sp, f"M{m}-{i:03d}", opt_tool.MOD_NAMES[m])
            it["module"] = f"M{m:02d}"
            items.append(it)
        except Exception as e:
            build_errs.append((i, str(e)))
    out, x2h, sv = spec_audit.per_item_validate(items)
    lv_fails = []
    for it in items:
        r = clv.check_item(it)
        if r["issues"]:
            lv_fails.append((it["id"], r["issues"][:2]))

    fails_detail = []
    for k, (st, f) in out.items():
        it = next(x for x in items if x["id"] == k)
        kws = _extract_stem_keywords(it["stem"])
        c_txt = next(o["text"] for o in it["options"] if o["label"] in it["answer"])
        o_txt = " ".join(o["text"] for o in it["options"] if o["label"] not in it["answer"])
        excl = [kw for kw in kws if kw in c_txt and kw not in o_txt]
        fails_detail.append((k, [(r, excl if r == "R10" else d[:80]) for r, d in f]))

    if verbose:
        print(f"=== M{m} specs={len(specs)} types={dict(cnt)} ===")
        if se:
            print(f"  SPEC ERRS ({len(se)}):")
            for e in se[:20]:
                print("   ", e)
        if build_errs:
            print("  BUILD ERRS:", build_errs)
        if fails_detail:
            print(f"  RULE FAILS ({len(fails_detail)}), X2={x2h}/{sv}={x2h/sv if sv else 0:.3f}:")
            for fd in fails_detail:
                print("   ", fd)
        if lv_fails:
            print(f"  LV FAILS ({len(lv_fails)}):", lv_fails[:10])
        if not se and not build_errs and not fails_detail and not lv_fails:
            print(f"  ALL CLEAN! X2={x2h}/{sv}={x2h/sv if sv else 0:.3f}")
    return specs, items


if __name__ == "__main__":
    mods = [int(x) for x in sys.argv[1:]] or list(range(1, 9))
    for m in mods:
        check_module(m)
