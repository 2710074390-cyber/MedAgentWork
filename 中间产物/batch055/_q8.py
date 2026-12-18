L=open("scripts/validate/rules_batch.py",encoding="utf-8").read().splitlines()
print("\n".join(f"{i+1}: {l}" for i,l in enumerate(L[666:760])))
