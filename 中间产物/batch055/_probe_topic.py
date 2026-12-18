# -*- coding: utf-8 -*-
"""按关键词定位教材印刷页。用法: python _probe_topic.py 肺癌 鳞癌 腺癌"""
import sys, anchor
for kw in sys.argv[1:]:
    hits = []
    for p, txt in anchor.PAGES.items():
        if kw in txt:
            hits.append(p)
    print(f"{kw}: {hits[:15]}")
