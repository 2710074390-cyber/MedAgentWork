L=open("scripts/batch_driver.py",encoding="utf-8").read().splitlines()
import re
for i,l in enumerate(L):
    if "def _gate_check" in l:
        print("\n".join(f"{j+1}: {x}" for j,x in enumerate(L[i:i+40], start=i)))
        break
