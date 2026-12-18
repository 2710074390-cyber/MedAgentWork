# -*- coding: utf-8 -*-
"""按 DRAFTS 与锚点表回写 spec_m01/m02 的 take/exp/q/p（按条目块定位，避免跨条目歧义）。"""
import json, sys, importlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _draft_check import DRAFTS  # noqa
from _verify_q import PAIRS  # noqa

ANCHOR = {bid: (q, p) for bid, q, p in PAIRS}

stem2key = {}
for f in ("by_spec_spec_m01.json", "by_spec_spec_m02.json"):
    for row in json.loads((HERE / "lv_fix" / f).read_text(encoding="utf-8")):
        qid = row["bank_id"].removeprefix("batch055-")
        stem2key[row["stem"]] = f"m{row['module'][1:]}-{qid}"

def replace_in_block(block, field, old, new):
    old_lit = f'{field}="{old}"'
    new_lit = f'{field}="{new}"'
    n = block.count(old_lit)
    if n != 1:
        raise SystemExit(f"块内 {field} 命中 {n} 次: {old[:30]}")
    return block.replace(old_lit, new_lit)

for m, rel in ((1, "specs/spec_m01.py"), (2, "specs/spec_m02.py")):
    mod = importlib.import_module(f"specs.spec_m{m:02d}")
    path = HERE / rel
    text = path.read_text(encoding="utf-8")
    changed = {"take": 0, "exp": 0, "q": 0, "p": 0}
    stems = [it["stem"] for it in mod.ITEMS]

    for i, it in enumerate(mod.ITEMS):
        key = stem2key.get(it["stem"])
        if not key or key not in DRAFTS:
            continue
        positions = [text.find(f'stem="{s}"') for s in stems]
        if any(p < 0 for p in positions):
            raise SystemExit("源码 stem 定位失败")
        start = positions[i]
        end = positions[i + 1] if i + 1 < len(stems) else len(text)
        new_take, new_exp = DRAFTS[key]
        new_q, new_p = ANCHOR[key]
        block = text[start:end]
        if it["take"] != new_take:
            block = replace_in_block(block, "take", it["take"], new_take); changed["take"] += 1
        if it["exp"] != new_exp:
            block = replace_in_block(block, "exp", it["exp"], new_exp); changed["exp"] += 1
        if it["q"] != new_q:
            block = replace_in_block(block, "q", it["q"], new_q); changed["q"] += 1
        if it["p"] != new_p:
            old_pat, new_pat = f' p={it["p"]},', f' p={new_p},'
            if block.count(old_pat) != 1:
                raise SystemExit(f"块内 p 命中 {block.count(old_pat)}: {key}")
            block = block.replace(old_pat, new_pat); changed["p"] += 1
        text = text[:start] + block + text[end:]

    path.write_text(text, encoding="utf-8")
    print(f"m{m:02d} 回写: {changed}")
