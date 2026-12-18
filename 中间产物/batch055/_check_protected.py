# -*- coding: utf-8 -*-
"""比对备份与现 spec：受保护字段必须逐题一致。"""
import sys, importlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PROTECTED = ["ans", "opts", "why", "mech", "mi", "b", "d", "kp", "tp"]
for m in (1, 2):
    cur = importlib.import_module(f"specs.spec_m{m:02d}").ITEMS
    bak_src = (HERE / f"specs/spec_m{m:02d}.py.bak_lv").read_text(encoding="utf-8")
    # 备份用临时模块加载
    import types, re
    g = {"__name__": f"bak_m{m}"}
    exec(compile(bak_src, f"spec_m{m:02d}.bak_lv", "exec"), g)
    bak = g["ITEMS"]
    assert len(cur) == len(bak), (m, len(cur), len(bak))
    bad = 0
    for i, (c, b) in enumerate(zip(cur, bak)):
        for f in PROTECTED:
            if c.get(f) != b.get(f):
                bad += 1
                print(f"m{m} #{i+1} 字段 {f} 被改动!")
    print(f"m{m:02d}: {len(cur)} 题，受保护字段差异 {bad}")
