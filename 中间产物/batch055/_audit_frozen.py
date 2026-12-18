# -*- coding: utf-8 -*-
import io, sys, types
sys.path.insert(0, '.')
def load(p):
    x = types.ModuleType('t')
    exec(compile(io.open(p, encoding='utf-8').read(), p, 'exec'), x.__dict__)
    return x.ITEMS
cur = load('specs/spec_ky.py')
bak = load('specs/spec_ky.py.bak')
FROZ = ['ans','q','p','b','d','kp','tp','mi','mech']
bad = []
for i,(a,b) in enumerate(zip(cur,bak),1):
    for f in FROZ:
        if a[f] != b[f]:
            bad.append(f'#{i} {f}')
print('冻结字段 vs 原始 .bak 差异:', len(bad))
for x in bad: print(' ', x)
