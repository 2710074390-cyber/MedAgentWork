# -*- coding: utf-8 -*-
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
FIELDS = ["take", "exp", "q", "p"]
for m in (1, 2):
    cur = __import__(f"specs.spec_m{m:02d}", fromlist=["ITEMS"]).ITEMS
    g = {"__name__": f"bak{m}"}
    exec(compile((HERE / f"specs/spec_m{m:02d}.py.bak_lv").read_text(encoding="utf-8"),
                  f"bak{m}", "exec"), g)
    bak = g["ITEMS"]
    counts = {f: 0 for f in FIELDS}
    for c, b in zip(cur, bak):
        for f in FIELDS:
            if c.get(f) != b.get(f):
                counts[f] += 1
    print(f"m{m:02d}: {counts}")
