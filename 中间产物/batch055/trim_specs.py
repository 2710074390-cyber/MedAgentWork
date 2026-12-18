# -*- coding: utf-8 -*-
"""按索引裁剪 spec_m01 / spec_m02，使 M01=23、M02=15 道原创（合计 38），
配合考研 12 道（M01 7 / M02 5）恰好落到模块目标 30 / 20 与全库题型配额。
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CUTS = {1: {9, 10, 12, 16, 20, 21}, 2: {2, 8, 15, 16}}

for m, drop in CUTS.items():
    p = HERE / "specs" / f"spec_m{m:02d}.py"
    src = p.read_text(encoding="utf-8")
    head, sep, body = src.partition("\nITEMS = [\n")
    assert sep, p
    blocks = re.split(r"(?m)^(?=    dict\()", body)
    pre, blocks = blocks[0], blocks[1:]
    keep = [b for i, b in enumerate(blocks) if i not in drop]
    print(f"m{m:02d}: {len(blocks)} -> {len(keep)} (dropped {sorted(drop)})")
    tail = "]" if body.rstrip().endswith("]") else "]\n"
    new = head + sep + "".join(keep)
    if not new.rstrip().endswith("]"):
        new = new.rstrip() + "\n]"
    p.write_text(new, encoding="utf-8")
