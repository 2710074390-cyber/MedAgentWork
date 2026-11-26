# -*- coding: utf-8 -*-
"""更新站点 index.html 中「传染病学（教师重点版）」题库条目的元数据。"""
from pathlib import Path

P = Path(r"C:\Users\38063\Desktop\_site-publish2\index.html")
OLD = ("{name:'传染病学（教师重点版）',pdf:'大四上/题库/传染病学·教师重点版题库.pdf',count:250,"
       "format:'PDF',size:'4.0 MB',tags:['教师重点版'],desc:'A1 76 · 判断 76 · A2 58 · X 20 · 案例 20 · "
       "250 题 · 逐题对应 40 条教师重点锚点'},")
NEW = ("{name:'传染病学（教师重点版）',pdf:'大四上/题库/传染病学·教师重点版题库.pdf',count:250,"
       "format:'PDF',size:'2.9 MB',tags:['教师重点版','比例重排'],desc:'A1 85 · A2 62 · 判断 59 · X 15 · "
       "案例 29 · 250 题 · 按卷面比例重排 · 答案位置已随机化'},")

s = P.read_text(encoding="utf-8")
assert OLD in s, "未找到旧条目"
P.write_text(s.replace(OLD, NEW), encoding="utf-8")
print("index updated")
