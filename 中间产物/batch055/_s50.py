import re,io
s=io.open("scripts/review_scorecard.py",encoding="utf-8").read()
for m in re.finditer(r'add_argument\((.{0,110})',s): print(m.group(1).replace("\n"," ")[:110])
