# -*- coding: utf-8 -*-
"""spec_ky.py 源码级反斜杠归一化（opts/why 残留；exp/take/stem 上轮已清）。
旧题库转义有单/双反斜杠，统一按语义归一：\\sim→～, \\%→%, \\circ→°,
数字\数字→数字～数字，%后反斜杠区间→%～数字，周\数字→周～数字。
只动反斜杠，不动其它字符、答案、选项顺序与配额。"""
import io, re, ast

PATH = r"中间产物\batch055\specs\spec_ky.py"
src = io.open(PATH, encoding="utf-8").read()
before = src.count("\\")

src = re.sub(r"\\+sim", "～", src)
src = re.sub(r"\\+%", "%", src)
src = re.sub(r"\\+circ", "°", src)
src = re.sub(r"(\d)\\+(\d)", r"\1～\2", src)
src = re.sub(r"%\\+(\d)", r"%～\1", src)
src = re.sub(r"周\\+(\d)", r"周～\1", src)

after = src.count("\\")
io.open(PATH, "w", encoding="utf-8", newline="").write(src)
ast.parse(src)
print(f"反斜杠: 清洗前 {before} → 清洗后 {after}")
