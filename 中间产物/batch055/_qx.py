s=open("gate_check.py",encoding="utf-8").read()
i=s.find("def _lineage_issues")
print(s[i:i+2500])
