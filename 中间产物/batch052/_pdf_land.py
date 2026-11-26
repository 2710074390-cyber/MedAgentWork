# -*- coding: utf-8 -*-
"""把 raw PDF 元数据洗掉 HeadlessChrome 并落位到站点目录 + 中间产物。"""
import shutil
from pathlib import Path

import fitz

BASE = Path(r"C:\Users\38063\Desktop\MedAgentWork")
raw = BASE / "中间产物" / "batch052" / "题库_b052_raw.pdf"
dst = BASE / "大四上" / "题库" / "传染病学·教师重点版题库.pdf"
mid = BASE / "中间产物" / "batch052" / "题库_b052.pdf"

doc = fitz.open(raw)
meta = doc.metadata or {}
meta["creator"] = "Microsoft Edge"
meta["producer"] = "Microsoft Edge"
tmp = raw.with_suffix(".meta.pdf")
doc.set_metadata(meta)
doc.save(tmp, garbage=3, deflate=True)
doc.close()

shutil.copyfile(tmp, dst)
shutil.copyfile(tmp, mid)
doc2 = fitz.open(dst)
print("pages", doc2.page_count, "creator", doc2.metadata.get("creator"), "bytes", dst.stat().st_size)
doc2.close()
