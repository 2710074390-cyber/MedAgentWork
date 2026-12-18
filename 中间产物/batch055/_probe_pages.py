# -*- coding: utf-8 -*-
"""打印指定印刷页的教材原文。用法: python _probe_pages.py 257 258 259"""
import sys, anchor
for p in (int(x) for x in sys.argv[1:]):
    txt = anchor.PAGES.get(p)
    print(f"\n===== P{p} =====")
    print(txt if txt is not None else "(无此页)")
