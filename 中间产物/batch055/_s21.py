S=open("scripts/batch_driver.py",encoding="utf-8").read()
for key in ["def boundary_a4","def boundary_lv","def boundary_a5","def boundary_final"]:
    i=S.find(key)
    print("="*30,key)
    print(S[i:i+1800])
