import re,io
s=io.open("scripts/check_keypoint_coverage.py",encoding="utf-8").read()
for m in re.finditer(r'add_argument\((.{0,110})',s): print(m.group(1).replace("\n"," ")[:110])
