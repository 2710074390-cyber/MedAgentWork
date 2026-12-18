S=open("gate_check.py",encoding="utf-8").read()
i=S.find("_strict_a3_a4_binding")
while i!=-1:
    print("----", i)
    print(S[max(0,i-500):i+700])
    i=S.find("_strict_a3_a4_binding", i+1)
    if i>len(S): break
