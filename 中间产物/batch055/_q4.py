L=open("scripts/check_learning_value.py",encoding="utf-8").read().splitlines()
print("\n".join(f"{i+1}: {l}" for i,l in enumerate(L[95:125])))
