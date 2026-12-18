import re, glob, os, importlib, sys
sys.path.insert(0,".")
for f in sorted(glob.glob("specs/spec_*.py")):
    s=open(f,encoding="utf-8").read()
    n=len(re.findall(r'\bd="L[1-4]"', s))
    mod=importlib.import_module("specs."+os.path.basename(f)[:-3])
    print(os.path.basename(f), "d字段", n, "ITEMS", len(mod.ITEMS))
