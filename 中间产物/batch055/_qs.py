import re
s=open("gate_check.py",encoding="utf-8").read()
i=s.find("agent3_done")
print(s[max(0,i-1500):i+1500])
