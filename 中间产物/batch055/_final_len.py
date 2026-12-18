# -*- coding: utf-8 -*-
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
for m in (1, 2):
    mod = __import__(f"specs.spec_m{m:02d}", fromlist=["ITEMS"])
    bad = []
    for i, it in enumerate(mod.ITEMS, 1):
        lt, le = len(it["take"].strip()), len(it["exp"].strip())
        if lt < 30 or le < 60:
            bad.append((i, lt, le))
    print(f"m{m:02d}: {len(mod.ITEMS)} 题, 长度不达标 {bad}")
