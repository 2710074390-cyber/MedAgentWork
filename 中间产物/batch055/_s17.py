import io
s=io.open("中间产物/batch055/specs/spec_m12.py",encoding="utf-8").read()
i=s.find("方肩畸形")
print(s[max(0,i-300):i+2200])
