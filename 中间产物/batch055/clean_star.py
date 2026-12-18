# -*- coding: utf-8 -*-
"""清掉 spec 里题干残留的 Markdown 加粗标记（**不包括** → 不包括），只动 stem 里的 ** 符号。"""
import io, re, shutil

FILES = [r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch055\specs\spec_m09.py",
         r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch055\specs\spec_m12.py"]

for p in FILES:
    s = io.open(p, encoding="utf-8").read()
    shutil.copyfile(p, p + ".starbak")
    n = len(re.findall(r"\*\*", s))
    s2 = s.replace("**", "")
    io.open(p, "w", encoding="utf-8").write(s2)
    print(p.split("\\")[-1], "removed ** pairs:", n // 2)