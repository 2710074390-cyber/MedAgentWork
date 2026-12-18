import json,io,re
bank=json.load(io.open("中间产物/batch055/ALL_questions.json",encoding="utf-8"))
used=set()
for x in bank:
    v=x.get("keypoint_ref")
    l=json.loads(v) if isinstance(v,str) else (v or [])
    for k in l: used.add(str(k))
print(len(used))
ks=set()
for i in range(1,119): ks.add(f"第{i}条")
print("missing:",sorted(ks-used, key=lambda s:int(re.search(r'\d+',s).group())))
# 检查清单里的条目标题
import io
md=io.open("输入素材/大四上/外科学/外科学（二）_教师重点_锚定清单_20261218.md",encoding="utf-8").read()
for m in sorted(ks-used,key=lambda s:int(re.search(r'\d+',s).group())):
    n=re.search(r'\d+',m).group()
    for line in md.splitlines():
        if re.match(rf"^\s*[-*#|\s]*{n}[\.\、\)\s|]", line.strip()) or f"第{n}条" in line:
            print(m,"->",line.strip()[:120]); break
