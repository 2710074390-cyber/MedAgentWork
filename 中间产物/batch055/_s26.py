L=open("scripts/workflow_state.py",encoding="utf-8").read().splitlines()
print("\n".join(f"{i+216}: {l}" for i,l in enumerate(L[215:275])))
