L=open("scripts/batch_driver.py",encoding="utf-8").read().splitlines()
import re
start=None
for i,l in enumerate(L):
    if "def gate_a3" in l or "def _a3" in l or "def check_a3" in l: start=i
print("\n".join(f"{i+1}: {l}" for i,l in enumerate(L) if False))
for i,l in enumerate(L):
    if re.search(r"def .*a3|def .*a4", l): print(i+1, l)
