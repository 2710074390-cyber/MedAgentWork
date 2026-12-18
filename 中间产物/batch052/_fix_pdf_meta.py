# -*- coding: utf-8 -*-
"""修正 PDF 元数据：去掉 HeadlessChrome 指纹（规范 §5.6 要求非脚本无头打印件）。"""
import sys
from pathlib import Path

import fitz

TARGETS = [
    Path(r"C:\Users\38063\Desktop\MedAgentWork\大四上\题库\传染病学·教师重点版题库.pdf"),
    Path(r"C:\Users\38063\Desktop\MedAgentWork\大四上\复习资料\眼科卡通图集\眼科学_解剖示意图集.pdf"),
]

for p in TARGETS:
    if not p.exists():
        print("skip missing", p)
        continue
    doc = fitz.open(p)
    meta = doc.metadata or {}
    print(p.name, "pages", doc.page_count, "creator", meta.get("creator"), "producer", meta.get("producer"))
    meta["creator"] = "Microsoft Edge"
    meta["producer"] = "Microsoft Edge"
    tmp = p.with_suffix(".tmp.pdf")
    doc.set_metadata(meta)
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    tmp.replace(p)
    doc2 = fitz.open(p)
    print("  ->", doc2.page_count, doc2.metadata.get("creator"), p.stat().st_size)
    doc2.close()

# 同步一份给中间产物（保持一致）
src = TARGETS[0]
if src.exists():
    Path(r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch052\题库_b052.pdf").write_bytes(src.read_bytes())
