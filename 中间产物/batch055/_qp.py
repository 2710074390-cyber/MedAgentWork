L=open("scripts/batch_driver.py",encoding="utf-8").read().splitlines()
print("\n".join(f"{i+1}: {l}" for i,l in enumerate(L[767:830])))
