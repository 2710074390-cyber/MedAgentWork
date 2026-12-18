# -*- coding: utf-8 -*-
"""抽取 TKC 主复习资料的卡头（模块/条号/标题/页码），供生成附录五、六使用。"""
import json
import re
from pathlib import Path

MD = Path("复习资料/外科学教师重点版/外科学（二）教师重点版_TKC_主复习资料.md")
lines = MD.read_text(encoding="utf-8").splitlines()

KP_RE = re.compile(r"（第(\d+)条｜P(\d+)）\s*$")
MOD_RE = re.compile(r"^##\s*模块(\d+)：(.+?)（M\d+）")

rows, cur_mod, cur_name = [], 0, ""
for ln in lines:
    m = MOD_RE.match(ln)
    if m:
        cur_mod, cur_name = int(m.group(1)), m.group(2).strip()
        continue
    if not ln.startswith("#### "):
        continue
    head = ln[5:].strip()
    m = KP_RE.search(head)
    if not m:
        continue
    head = head[:m.start()].strip()
    level = ""
    if head.startswith("【") or "【" in head[:6]:
        i, j = head.find("【"), head.find("】")
        if i >= 0 and j > i:
            level = head[i + 1:j].strip()
            head = head[:i] + head[j + 1:]
    head = re.sub(r"^[🔴🟡🟢⚪🔵]+\s*", "", head).strip()
    rows.append({
        "keypoint": int(m.group(1)), "title": head, "level": level,
        "page": int(m.group(2)), "module": cur_mod, "module_name": cur_name,
    })

rows.sort(key=lambda r: r["keypoint"])
kps = [r["keypoint"] for r in rows]
missing = [i for i in range(1, 119) if i not in set(kps)]
print("卡数", len(rows), "唯一条号", len(set(kps)), "缺条", missing)
print("页码", min(r["page"] for r in rows), "-", max(r["page"] for r in rows))
print("同级重复标题", len(rows) - len({(r['keypoint'], r['title']) for r in rows}))
Path("中间产物/batch055/md_cards.json").write_text(
    json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
for r in rows[:2] + rows[-2:]:
    print(r)