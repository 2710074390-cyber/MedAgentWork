import re,io,os
for f in ["scripts/qbank.py"]:
    if os.path.exists(f):
        s=io.open(f,encoding="utf-8").read()
        print(f,len(s))
        for m in re.finditer(r'add_argument\((.{0,100})',s): print(" ",m.group(1).replace("\n"," ")[:100])
        for m in re.finditer(r'add_parser\((.{0,60})',s): print("  parser:",m.group(1)[:60])
