L=open("scripts/workflow_state.py",encoding="utf-8").read().splitlines()
print("\n".join(f"{i+53}: {l}" for i,l in enumerate(L[52:92])))
