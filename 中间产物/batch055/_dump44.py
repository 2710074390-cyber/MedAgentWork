# -*- coding: utf-8 -*-
import io, types, json
def load(p):
    x=types.ModuleType('t'); exec(compile(io.open(p,encoding='utf-8').read(),p,'exec'),x.__dict__); return x.ITEMS
it=load('specs/spec_ky.py')
out=[]
for i,q in enumerate(it,1):
    wh=q['why']
    if len(set(wh))<len(wh):
        out.append({'idx':i,'t':q['t'],'stem':q['stem'],'opts':q['opts'],'ans':q['ans'],
                    'exp':q['exp'],'why':wh})
io.open('_tmp44.json','w',encoding='utf-8').write(json.dumps(out,ensure_ascii=False,indent=1))
print('count',len(out))
for o in out:
    print('#',o['idx'],o['t'],'ans=',o['ans'])
    print('  S:',o['stem'])
    for j,op in enumerate(o['opts']):
        print('    [%d] %s'%(j,op))
