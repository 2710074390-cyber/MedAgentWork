import re
s=open("scripts/validate/rules_batch.py",encoding="utf-8").read()
i=s.find("def check_x8")
print(s[i:i+2600])
