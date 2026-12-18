S=open("scripts/batch_driver.py",encoding="utf-8").read()
i=S.find("def _paths")
print(S[i:i+1600])
