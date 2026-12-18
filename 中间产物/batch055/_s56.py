import sys,json,io
sys.path.insert(0,r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch055")
import importlib, build_bank
importlib.reload(build_bank)
import specs.spec_m01 as m
it=m.ITEMS[1]
print("ce:",repr(it.get("ce")), "len:",len((it.get("ce") or "").strip()))
print("q:",it["q"][:30])
out=build_bank.build([1], out_name="_tmp_m01.json")
print(json.dumps(out[1]["concepts"],ensure_ascii=False))
