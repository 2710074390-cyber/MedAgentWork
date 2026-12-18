import io,re
t=io.open("输入素材/大四上/外科学/外科学_第10版_v1.txt",encoding="utf-8",errors="replace").read()
idx=[m.start() for m in re.finditer("乙状结肠扭转",t)]
print(len(idx))
for i in idx[:6]:
    print(">>>",re.sub(r"\s+"," ",t[i-200:i+400]))
    print("-"*70)
