S=open("scripts/batch_driver.py",encoding="utf-8").read()
i=S.find('def boundary_r2')
print(S[i:i+1500])
