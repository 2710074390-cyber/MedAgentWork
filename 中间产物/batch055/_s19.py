import io,re
s=io.open("中间产物/batch055/specs/spec_m12.py",encoding="utf-8").read()
for m in re.finditer(r'stem="([^"]{0,60})',s):
    seg=s[m.start()-10:m.start()+200]
    if 't="B1"' in s[max(0,m.start()-80):m.start()]:
        print(m.start(), m.group(1)[:55])
