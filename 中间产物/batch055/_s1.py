import json,io
p="质检报告/batch054/A3_质检报告.json"
d=json.load(io.open(p,encoding="utf-8"))
def sk(o,pre=""):
    if isinstance(o,dict):
        for k,v in o.items():
            t=type(v).__name__
            print(f"{pre}{k}: {t}" + (f" = {str(v)[:60]}" if not isinstance(v,(dict,list)) else ""))
            if isinstance(v,dict) and len(pre)<8: sk(v,pre+"  ")
            if isinstance(v,list) and v and isinstance(v[0],dict) and len(pre)<8:
                print(f"{pre}  [0] keys: {list(v[0])}")
sk(d)
