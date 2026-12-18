import sys,io,subprocess,json
sys.path.insert(0,r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch055")
sys.path.insert(0,r"C:\Users\38063\Desktop\MedAgentWork")
import build_bank
items=build_bank.build([10], out_name="_tmp_m10b.json")
p=r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch055\_tmp_m10b.json"
r=subprocess.run([sys.executable,"-m","scripts.validate","--file",p,"--no-report","--batch","batch055"],cwd=r"C:\Users\38063\Desktop\MedAgentWork",capture_output=True,text=True,encoding="utf-8",errors="replace")
out=r.stdout
import re
for line in out.splitlines():
    if "✗" in line or "FAIL" in line or "R1" in line:
        print(line)
