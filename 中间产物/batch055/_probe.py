import re
p='输入素材/大四上/外科学/外科学_第10版_v1.txt'
t=open(p,encoding='utf-8',errors='ignore').read()
pages=re.split(r'===== 第 (\d+) 页 =====',t)
# pages[0] preamble, then page number, text...
print(len(pages), pages[1][:30], len(pages[2]))
def find(q):
    idx=t.find(q)
    if idx<0: return None
    # count page markers before idx
    n=len(re.findall(r'===== 第 \d+ 页 =====',t[:idx]))
    return n, t[max(0,idx-40):idx+60].replace('\n',' ')
for q in ['第4～7肋','反常呼吸','橘皮样','Codman','5P','Charcot','Reynolds','Whipple']:
    print(q, find(q))
