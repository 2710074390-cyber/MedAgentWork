import re
for f in ["scripts/check_bank_conformance.py","scripts/check_learning_value.py"]:
    s=open(f,encoding="utf-8").read()
    print("=== ",f)
    for m in re.finditer(r"add_argument\((.{0,120})", s):
        print(" ", m.group(1).replace("\n"," ")[:120])
