import re
p="中间产物/batch055/plan_difficulty.py"
s=open(p,encoding="utf-8").read()
s=s.replace("MARGIN = 0.235", "MARGIN = 0.26").replace("DEV = 0.08", "DEV = 0.10")
s=s.replace("if tvd(shares(agg), glob) > 0.02", "if tvd(shares(agg), glob) > 0.03")
open(p,"w",encoding="utf-8").write(s)
print("patched")
