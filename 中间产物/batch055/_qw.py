s=open("gate_check.py",encoding="utf-8").read()
i=s.find("def _batch_binding_issues")
print(s[i:i+1800])
