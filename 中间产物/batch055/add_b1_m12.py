# -*- coding: utf-8 -*-
"""给 spec_m12.py 的 12 道 B1 题补 b1 组号（成对同组），只插入一个字段。"""
import io, re, shutil

P = r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch055\specs\spec_m12.py"
s = io.open(P, encoding="utf-8").read()
shutil.copyfile(P, P + ".b1bak")

# 按出现顺序给 12 个 B1 dict 编号：每两道一组
occ = [m.start() for m in re.finditer(r'dict\(t="B1", stem=', s)]
assert len(occ) == 12, len(occ)

out, last, cnt = [], 0, 0
for k, pos in enumerate(occ):
    tag = str(k // 2 + 1)
    out.append(s[last:pos])
    out.append(f'dict(t="B1", b1="{tag}", stem=')
    last = pos + len('dict(t="B1", stem=')
    cnt += 1
out.append(s[last:])
s2 = "".join(out)

io.open(P, "w", encoding="utf-8").write(s2)
print("inserted", cnt)
print("b1 count:", len(re.findall(r'b1="', s2)))
print("t=B1 count:", len(re.findall(r't="B1"', s2)))