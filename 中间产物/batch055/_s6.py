import re,io,os
p="scripts/validate/__init__.py"
print(os.path.exists(p))
for f in ["scripts/validate/__main__.py","scripts/validate/cli.py"]:
    if os.path.exists(f):
        s=io.open(f,encoding="utf-8").read()
        print("==",f,len(s))
        for m in re.finditer(r"add_argument\((.{0,110})", s): print("  ",m.group(1).replace("\n"," ")[:110])
