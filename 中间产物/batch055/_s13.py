import io,re
s=io.open("中间产物/batch055/specs/spec_ky.py",encoding="utf-8").read()
i=s.find("GS-2005-100")
print(s[max(0,i-900):i+1400])
