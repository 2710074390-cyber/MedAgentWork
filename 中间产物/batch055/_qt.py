s=open("gate_check.py",encoding="utf-8").read()
i=s.find("GATE-A3")
while i!=-1 and i<len(s):
    seg=s[i-200:i+200]
    if "def " in seg or "D20" in seg:
        print("----",i)
        print(s[max(0,i-600):i+1200])
        break
    i=s.find("GATE-A3", i+1)
