import io,re
t=io.open("输入素材/大四上/外科学/外科学_第10版_v1.txt",encoding="utf-8",errors="replace").read()
for m in re.finditer("鸟嘴|杯口",t):
    print("...",t[max(0,m.start()-160):m.start()+120].replace("\n"," "))
    print("-"*60)
