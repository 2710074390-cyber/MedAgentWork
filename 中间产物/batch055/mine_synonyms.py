# -*- coding: utf-8 -*-
"""从正文里挖「又称/简称/亦称/俗称」型同义表述，输出候选供人工筛（只读）。"""
import json
import re
from pathlib import Path

MD = Path("中间产物/batch055/_bak/review_before_appendix.md")
text = MD.read_text(encoding="utf-8")
CARDS = json.loads(Path("中间产物/batch055/md_cards.json").read_text(encoding="utf-8"))

HEAD_RE = re.compile(r"^####\s.*?（第(\d+)条｜P(\d+)）\s*$", re.M)
marks = [(int(m.group(1)), m.start()) for m in HEAD_RE.finditer(text)]
seg = {}
for i, (kp, pos) in enumerate(marks):
    end = marks[i + 1][1] if i + 1 < len(marks) else len(text)
    seg[kp] = text[pos:end]

PAT = re.compile(r"(?P<x>[\u4e00-\u9fffA-Za-z0-9（）()·,\- ]{2,24}?)(?:又|也|亦)?(?:称|简称|俗称|称为|叫做)(?P<y>[\u4e00-\u9fffA-Za-z0-9（）()·,\-、 ]{2,20})")
out = []
for kp, s in seg.items():
    for m in PAT.finditer(s):
        x = m.group("x").strip(" ，。；：、（）()")
        y = m.group("y").strip(" ，。；：、（）()")
        if len(x) < 3 or len(y) < 2:
            continue
        out.append((kp, x[-14:], y[:14]))
seen = set()
for kp, x, y in out:
    key = (kp, y)
    if key in seen:
        continue
    seen.add(key)
    print(f"第{kp}条 | {x} → {y}")