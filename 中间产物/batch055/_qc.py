import re, glob, os
for f in sorted(glob.glob("中间产物/batch055/specs/spec_*.py")):
    s=open(f,encoding="utf-8").read()
    d=re.findall(r'\bd="L[1-4]"', s); b=re.findall(r'\bb="(?:记忆|理解|应用|分析)"', s); st=re.findall(r'\bs=\d', s)
    print(os.path.basename(f), "d:",len(d), "b:",len(b), "s:",len(st))
