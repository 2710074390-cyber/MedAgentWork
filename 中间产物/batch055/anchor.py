# -*- coding: utf-8 -*-
"""教材锚点定位（外科学 第10版 TXT → 印刷页 = TXT 页 − 39）。

全书拼成一条归一化长串（去空白/标点/连字符），一次 find 即定位，再按页边界反查印刷页。
这样「句子跨行、跨页、连字符断词」都能命中，速度恒定。

用法:
  python anchor.py "第4～7肋骨较长而纤薄"      # 打印命中印刷页与上下文
  python anchor.py --check "句子" 257          # 校验作者标注的页码（退出码 0=一致）
"""
from __future__ import annotations

import bisect
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
TXT = BASE / "输入素材" / "大四上" / "外科学" / "外科学_第10版_v1.txt"
OFFSET = 39
_NORM_RE = re.compile(r"[\s，。；：、,.;:!?！？\"'“”‘’（）()【】\[\]《》<>·\-—–…～~]+")


def norm(s: str) -> str:
    return _NORM_RE.sub("", s or "")


def _load():
    raw = TXT.read_text(encoding="utf-8", errors="replace")
    parts = re.split(r"=====\s*第\s*(\d+)\s*页\s*=====", raw)
    pages = {}
    for i in range(1, len(parts) - 1, 2):
        pages[int(parts[i]) - OFFSET] = re.sub(r"[ \t\u3000]+", "", parts[i + 1].replace("\n", ""))
    return pages


PAGES = _load()
_normed = {p: norm(t) for p, t in PAGES.items()}
BOOK = "".join(_normed[p] for p in sorted(PAGES))
_ORDER = sorted(PAGES)
_STARTS = []
_acc = 0
for p in _ORDER:
    _STARTS.append(_acc)
    _acc += len(_normed[p])


def _page_at(idx: int) -> int:
    return _ORDER[bisect.bisect_right(_STARTS, idx) - 1]


def find(quote: str, page: int | None = None, min_page: int | None = None) -> tuple[int | None, str | None]:
    qn = norm(quote)
    if not qn:
        return None, None
    start = 0
    while True:
        idx = BOOK.find(qn, start)
        if idx < 0:
            return None, None
        p = _page_at(idx)
        if min_page is None or p >= min_page:
            return p, BOOK[max(0, idx - 120): idx + len(qn) + 120]
        start = idx + 1


def shortest_anchor(text: str, min_len: int = 8, min_page: int | None = None) -> tuple[int | None, str | None]:
    """把一段文字缩到教材里确实存在的片段，返回 (印刷页, 命中的片段)。"""
    t = norm(text)
    if not t:
        return None, None
    if len(t) <= min_len:
        p, _ = find(t, min_page=min_page)
        return (p, t) if p is not None else (None, None)
    for L in range(min(len(t), 40), min_len - 1, -1):
        for start in range(0, len(t) - L + 1):
            frag = t[start:start + L]
            p, _ = find(frag, min_page=min_page)
            if p is not None:
                return p, frag
    return None, None


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        raise SystemExit(2)
    if args[0] == "--check":
        q, want = args[1], int(args[2])
        p, ctx = find(q)
        print(f"命中印刷页: {p}（作者标注 {want}）")
        print(f"上下文: {ctx}")
        raise SystemExit(0 if p == want else 1)
    q = args[0]
    p, ctx = find(q)
    if p is None:
        p2, frag = shortest_anchor(q)
        if p2 is None:
            print("全书无此片段，请改写引文（换教材原句的关键子句）")
            raise SystemExit(1)
        print(f"原句未整句命中；可用片段: {frag} @ P{p2}")
        raise SystemExit(1)
    print(f"命中印刷页: P{p}")
    print(f"上下文: {ctx}")