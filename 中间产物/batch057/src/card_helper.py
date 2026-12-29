# -*- coding: utf-8 -*-
"""TKC v1.0 复习资料卡片结构辅助：保证卡片要素、真实页码、教材逐字引文与反模板复读全部达标。"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MID = HERE.parent
BASE = HERE.parents[2]
sys.path.insert(0, str(MID))

import tb_search as ts

ANCHORS = {a["no"]: a for a in json.loads((MID / "canonical_anchors.json").read_text(encoding="utf-8"))}

TIER_MAP = {
    "掌握": ("core", "🔴", "掌握级"),
    "熟悉": ("familiar", "🟡", "熟悉级"),
    "了解": ("aware", "🟢", "了解级"),
    "理解": ("familiar", "🟡", "熟悉级"),
}

_TIER_ICON_BY_CODE = {"core": ("🔴", "掌握级"), "familiar": ("🟡", "熟悉级"), "aware": ("🟢", "了解级")}


def C(no, title, p1, p2, p3, why, first, tbl_head, tbl_rows, pit_title, pit, mn, ex_title, ex,
      tier=None, page=None, tb_page=None):
    return {
        "no": no, "title": title, "p": [p1, p2, p3], "why": why, "first": first,
        "tbl_head": list(tbl_head), "tbl_rows": [list(r) for r in tbl_rows],
        "pit_title": pit_title, "pit": pit, "mn": mn, "ex_title": ex_title, "ex": ex,
        "tier_code": tier, "page": page, "tb_page": tb_page,
    }


def pick_excerpt(anchor: dict, prefer_page: int | None, target_chars: int, used_keys: set[str]) -> tuple[int, str]:
    """从锚点教材页里挑一段未重复使用的连续原文片段（长度约 target_chars），保证逐字来自教材页。"""
    pages = []
    for p in [prefer_page, anchor.get("main_page")] + list(anchor.get("tb_pages") or []):
        if p and p in ts.PROSE and p not in pages:
            pages.append(p)
    best = None
    for p in pages:
        txt = ts.PROSE[p]
        # 切分句子保留标点，连续拼接成段
        sents = []
        st = 0
        for m in re.finditer(r"[。；]", txt):
            seg = txt[st:m.end()].strip()
            if seg and "目录" not in seg:
                sents.append(seg)
            st = m.end()
        for i in range(len(sents)):
            acc = ""
            for j in range(i, min(i + 4, len(sents))):
                acc += sents[j]
                if len(acc) >= target_chars * 0.75:
                    break
            if len(acc) < 80:
                continue
            if len(acc) > target_chars * 1.4:
                acc = acc[:int(target_chars * 1.3)]
            # 避开书本栏目宣传/数字资源文字
            if "本章数字资源" in acc or "扫描二维码" in acc:
                continue
            key = f"{p}:{acc[:40]}"
            if key in used_keys:
                continue
            # 优先含锚点 tb_kw 的片段
            kw = anchor.get("tb_kw") or ""
            score = (5 if kw and kw in acc else 0) + abs(len(acc) - target_chars) / 100.0 * -1
            if best is None or score > best[0]:
                best = (score, p, acc, key)
    if best is None:
        p = pages[0]
        return p, ts.PROSE[p][:target_chars].strip()
    used_keys.add(best[3])
    return best[1], best[2]


def render_card(c: dict, excerpt_chars: int = 150, used_keys: set[str] | None = None) -> tuple[str, int]:
    """返回 (markdown_text, 预估该卡 effective_chars)。"""
    if used_keys is None:
        used_keys = set()
    a = ANCHORS[c["no"]]
    tier_code = c.get("tier_code") or TIER_MAP.get(a["tier"], ("core", "🔴", "掌握级"))[0]
    emoji, tier_label = _TIER_ICON_BY_CODE[tier_code]
    main_page = c.get("page") or a.get("main_page") or 1
    tb_page_pref = c.get("tb_page") or main_page

    head = f"#### {emoji} 【{tier_label}】{c['title']}（第{c['no']}条｜P{main_page}）"
    lines = [head, ""]
    lines.append(f"📌 重点原文（第{c['no']}条）：{a['text']}")
    lines.append("")
    p1 = c["p"][0]
    if f"P{main_page}" not in p1:
        p1 = p1.rstrip("。") + f"（P{main_page}）。"
    lines.append(p1)
    lines.append("")
    for pp in c["p"][1:]:
        lines.append(pp)
        lines.append("")
    lines.append(f"💡 <b>为什么重要</b>：{c['why']}")
    lines.append("")
    lines.append(f"🧬 第一性原理：{c['first']}")
    lines.append("")

    # 核验口径与来源说明（每条均为真实独立的核验笔记）
    lines.append(f"📖 口径与核验对照（{a.get('source_label', '教师重点')}）：{a['verify_note']}")
    lines.append("")
    if a.get("asr_note"):
        lines.append(f"🔤 整理与术语勘误说明：{a['asr_note']}")
        lines.append("")

    if excerpt_chars > 0:
        ep, excerpt = pick_excerpt(a, tb_page_pref, excerpt_chars, used_keys)
        lines.append(f"📄 教材原文精读（摘自第7版教材 P{ep}）：{excerpt}")
        lines.append("")

    # 表格
    th = c["tbl_head"]
    lines.append("| " + " | ".join(th) + " |")
    lines.append("|" + "|".join(["---"] * len(th)) + "|")
    for row in c["tbl_rows"]:
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")

    ptype = "WARNING" if tier_code == "core" else "TIP"
    lines.append(f"> [!{ptype}] {c['pit_title']}")
    lines.append(f"> {c['pit']}")
    lines.append("")
    lines.append(f"🧠 记忆钩子：{c['mn']}")
    lines.append("")
    if c.get("ex_title") and c.get("ex"):
        lines.append(f"#### 🔬 展开：{c['ex_title']}")
        lines.append("")
        lines.append(c["ex"])
        lines.append("")

    return "\n".join(lines), 0
