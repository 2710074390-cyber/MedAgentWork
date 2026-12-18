S=open("gate_check.py",encoding="utf-8").read()
i=S.find("def check_agent4_done")
if i<0:
    import re
    for m in re.finditer(r"agent4_done", S): print(m.start())
print(S[i:i+2200])
