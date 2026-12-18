L=open("scripts/quality_gate.py",encoding="utf-8").read().splitlines()
print("\n".join(f"{i+300}: {l}" for i,l in enumerate(L[299:400])))
