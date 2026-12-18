# -*- coding: utf-8 -*-
"""B1 组内一致性 + 受保护字段核对。"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
LABELS = "ABCDE"
PROTECTED = ["stem", "exp", "take", "tp", "kp", "q", "p", "b", "d", "mi", "mech", "polarity", "ko"]

for m in (1, 2):
    mod = __import__(f"specs.spec_m{m:02d}", fromlist=["ITEMS"])
    g = {"__name__": f"bak{m}"}
    exec(compile((HERE / f"specs/spec_m{m:02d}.py.bak_b1").read_text(encoding="utf-8"),
                  f"bak{m}", "exec"), g)
    cur, bak = mod.ITEMS, g["ITEMS"]
    # 按 b1 分组
    groups = {}
    for it in cur:
        if it.get("b1"):
            groups.setdefault(it["b1"], []).append(it)
    print(f"===== m{m:02d} =====")
    for b1, items in sorted(groups.items()):
        opts_seq = [tuple(x["opts"]) for x in items]
        consistent = len(set(opts_seq)) == 1
        print(f"  {b1}: {len(items)} 题  opts一致={consistent}")
        for x in items:
            nwhy, nopt = len(x["why"]), len(x["opts"])
            ans_ok = all(a in LABELS[:nopt] for a in x["ans"])
            why_len = all(len(w) >= 20 for w in x["why"])
            print(f"    - why {nwhy}/opts {nopt}  ans={x['ans']}  合法={ans_ok}  why≥20字={why_len}")
        if not consistent:
            for s in opts_seq:
                print("      序列:", s)
    # 受保护字段（相对 bak_b1）
    bad = []
    for c, b in zip(cur, bak):
        for f in PROTECTED:
            if c.get(f) != b.get(f):
                bad.append((c["stem"][:16], f))
    print(f"  受保护字段差异: {len(bad)}  {bad if bad else ''}")
