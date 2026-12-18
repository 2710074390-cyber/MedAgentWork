# -*- coding: utf-8 -*-
import io, re, sys, types
def load(p):
    x=types.ModuleType('t'); exec(compile(io.open(p,encoding='utf-8').read(),p,'exec'),x.__dict__); return x.ITEMS
cur=load('specs/spec_ky.py')
bak=load('specs/spec_ky.py.bak')
base=load('specs/spec_ky.py.bak3')

FROZ=['ans','q','p','b','kp','tp','mi','mech']
bad=[]
for i,(a,b) in enumerate(zip(cur,bak),1):
    for f in FROZ:
        if a[f]!=b[f]: bad.append(f'冻结差异 #{i} {f}')
# 本轮 opts/d 应与 bak3 一致（前几轮已定型）
for i,(a,c) in enumerate(zip(cur,base),1):
    if a['opts']!=c['opts']: bad.append(f'opts 被改 #{i}')
    if a['d']!=c['d']: bad.append(f'd 被改 #{i}')

dup_q=[]
for i,q in enumerate(cur,1):
    wh=q['why']
    if len(set(wh))<len(wh): dup_q.append(i)
    for j,w in enumerate(wh):
        if len(w)<20: bad.append(f'#{i} 选项{j} why 仅{len(w)}字')
        if re.search(r'[A-E]\s*项',w): bad.append(f'#{i} 字母指代: {w}')
        if '本身符合教材' in w: bad.append(f'#{i} 通用句: {w}')

print('总题数:', len(cur))
print('存在重复 why 的题数:', len(dup_q), dup_q)
print('问题清单:', len(bad))
for x in bad[:30]: print(' ',x)
