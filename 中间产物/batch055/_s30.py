import io,re
t=io.open("输入素材/大四上/外科学/外科学_第10版_v1.txt",encoding="utf-8",errors="replace").read()
for kw in ["胆源性肝脓肿","肝脓肿"]:
    idx=[m.start() for m in re.finditer(kw,t)]
    print(kw,len(idx))
    for i in idx[:3]:
        print("  >>>",re.sub(r"\s+"," ",t[i-220:i+180]))
