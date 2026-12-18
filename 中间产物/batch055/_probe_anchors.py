# -*- coding: utf-8 -*-
"""列出 m01/m02 每题当前 q/p 与 anchor 命中页。"""
import sys, importlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))
import anchor

for m in (1, 2):
    mod = importlib.import_module(f"specs.spec_m{m:02d}")
    print(f"===== m{m:02d} =====")
    for i, it in enumerate(mod.ITEMS, 1):
        pg, ctx = anchor.find(it["q"], it["p"])
        flag = "OK" if pg == it["p"] else ("MISS" if pg is None else f"PAGE {pg}")
        print(f"#{i:02d} p={it['p']:>4} hit={str(pg):>5} {flag} | q={it['q'][:40]}")
