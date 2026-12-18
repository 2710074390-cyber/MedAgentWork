import sys,os,json,io
sys.path.insert(0,r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch055")
import build_bank, importlib
print("module file:", build_bank.__file__)
out=build_bank.build([1], out_name="_tmp_m01.json")
q=out[1]
print(q["id"], json.dumps(q["concepts"],ensure_ascii=False))
