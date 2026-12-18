# -*- coding: utf-8 -*-
"""教材检索小工具：python look.py "关键词" [窗口]"""
import re, sys
from pathlib import Path

TXT = Path(r"C:\Users\38063\Desktop\MedAgentWork\输入素材\大四上\外科学\外科学_第10版_v1.txt")
raw = TXT.read_text(encoding="utf-8", errors="replace")
parts = re.split(r"=====\s*第\s*(\d+)\s*页\s*=====", raw)
pages = {}
for i in range(1, len(parts) - 1, 2):
    pages[int(parts[i]) - 39] = re.sub(r"[ \t\u3000]+", "", parts[i + 1].replace("\n", ""))

q = sys.argv[1]
win = int(sys.argv[2]) if len(sys.argv) > 2 else 260
hits = 0
for p in sorted(pages):
    t = pages[p]
    idx = t.find(q)
    if idx >= 0:
        hits += 1
        print(f"--- P{p} ---")
        print(t[max(0, idx - win): idx + len(q) + win])
        if hits >= 6:
            break
if not hits:
    print("NOT FOUND:", q)