import re,io
s=io.open("scripts/validate.py",encoding="utf-8").read() if __import__("os").path.exists("scripts/validate.py") else ""
print(len(s))
for m in re.finditer(r"add_argument\((.{0,120})", s): print(" ",m.group(1).replace("\n"," ")[:120])
