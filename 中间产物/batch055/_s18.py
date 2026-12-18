import io,re,glob,os
for f in sorted(glob.glob("中间产物/batch055/specs/spec_*.py")):
    s=io.open(f,encoding="utf-8").read()
    n=len(re.findall(r't="B1"',s))
    nb=len(re.findall(r'b1=',s))
    print(os.path.basename(f), "B1:",n, "b1:",nb)
