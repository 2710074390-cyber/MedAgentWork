# -*- coding: utf-8 -*-
"""tb_search.py — 康复医学第7版教材本地页码检索与原文核验（印刷页直接取自PDF页眉，非推算）。"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGES = {int(k): v for k, v in json.loads((HERE / "textbook_pages.json").read_text(encoding="utf-8")).items()}

def norm_compact(s):
    # 去掉空白和连接空格，但保留标点供阅读比对；匹配时再出去标点
    return re.sub(r"\s+", "", s or "")

def norm_strict(s):
    return re.sub(r"[\s，。；：、,.;:!?！？\"'“”‘’（）()【】\[\]《》<>·\-—–…～~﹏|]", "", s or "")

def page_prose(p):
    """合并页内断行为连续散文（保留标点），方便截取完整句子。"""
    lines = PAGES[p].splitlines()
    out = []
    for l in lines:
        s = l.strip()
        if not s:
            continue
        out.append(s)
    # join lines: Chinese text wrapped across lines has no space between chars; join with nothing unless ascii boundary
    txt = ""
    for l in out:
        if not txt:
            txt = l
        elif (txt[-1].isascii() and txt[-1].isalnum()) and (l[0].isascii() and l[0].isalnum()):
            txt += " " + l
        else:
            txt += l
    return txt

PROSE = {p: page_prose(p) for p in sorted(PAGES)}
NORM_PROSE = {p: norm_strict(PROSE[p]) for p in PROSE}

def find_quote(quote, prefer_page=None):
    """在全书中按规范化逐字匹配 quote，返回 (印刷页, 页内散文) 。"""
    qn = norm_strict(quote)
    if not qn:
        return None, ""
    order = sorted(PROSE.keys(), key=lambda p: (0 if p == prefer_page else (1 if abs(p - (prefer_page or p)) <= 3 else 2), p))
    for p in order:
        if qn in NORM_PROSE[p]:
            return p, PROSE[p]
    # 跨页拼接兜底
    all_keys = sorted(PROSE.keys())
    joined = "".join(NORM_PROSE[p] for p in all_keys)
    # 为定位印刷页，维护前缀长度
    acc, starts = 0, []
    for p in all_keys:
        starts.append(acc)
        acc += len(NORM_PROSE[p])
    import bisect
    idx = joined.find(qn)
    if idx < 0:
        return None, ""
    p = all_keys[bisect.bisect_right(starts, idx) - 1]
    return p, PROSE[p]

def page_window(p, quote, span=240):
    """在指定印刷页 P 上截取 quote 所在处前后 span 字窗口，返回 (window_text, ok)。"""
    if p not in PROSE:
        return "", False
    qn = norm_strict(quote)
    txt = PROSE[p]
    # 在原文中按规范化索引映射回原文索引
    pos_map = []
    for i, ch in enumerate(txt):
        if not re.match(r"[\s，。；：、,.;:!?！？\"'“”‘’（）()【】\[\]《》<>·\-—–…～~﹏|]", ch):
            pos_map.append(i)
    raw_n = "".join(txt[i] for i in pos_map)
    idx = raw_n.find(qn)
    if idx < 0:
        # 页内找不到整句，返回页面前 span 片段
        return txt[:span*2], False
    a = pos_map[max(0, idx - span // 2)]
    b = pos_map[min(len(pos_map)-1, idx + len(qn) + span // 2)]
    return txt[max(0, a):b], True

def search(query, top=5, terms=None):
    kws = terms or [t for t in re.split(r"[\s,，、;；/]+", query) if len(t) >= 2]
    scored = []
    for p in sorted(PROSE.keys()):
        t = PROSE[p]
        score = 0
        for k in kws:
            kn = norm_strict(k)
            c = NORM_PROSE[p].count(kn)
            if c:
                score += c * (3 if len(k) >= 4 else 1)
        if score > 0:
            scored.append((score, p))
    scored.sort(key=lambda x: -x[0])
    return [(p, s) for s, p in scored[:top]]

if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print("usage: tb_search.py <query> [top] [--terms k1,k2,...]")
        raise SystemExit(2)
    top = 5
    terms = None
    if "--terms" in args:
        i = args.index("--terms")
        terms = args[i+1].split(",")
        args = args[:i] + args[i+2:]
    q = args[0]
    if len(args) > 1 and args[1].isdigit():
        top = int(args[1])
    for p, sc in search(q, top=top, terms=terms):
        print(f"=== P{p} (score={sc}) ===")
        print(PROSE[p][:1800])
