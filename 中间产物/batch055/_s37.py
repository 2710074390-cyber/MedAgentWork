import re,io
for f in ["scripts/kc_registry.py","scripts/pilot_baseline.py"]:
    s=io.open(f,encoding="utf-8").read()
    print("==",f)
    for m in re.finditer(r'add_argument\((.{0,110})',s): print("  ",m.group(1).replace("\n"," ")[:110])
