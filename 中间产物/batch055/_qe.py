p="中间产物/batch055/plan_difficulty.py"
s=open(p,encoding="utf-8").read()
s=s.replace("MARGIN = 0.26","MARGIN = 0.29").replace("DEV = 0.10","DEV = 0.14")
open(p,"w",encoding="utf-8").write(s)
