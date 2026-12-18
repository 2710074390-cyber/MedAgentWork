import io
s=io.open("中间产物/batch055/specs/spec_m10.py",encoding="utf-8").read()
i=s.find('b1="11"')
print(s[max(0,i-200):i+2000])
