# -*- coding: utf-8 -*-
import io, sys, types
sys.path.insert(0, '.')
def load(p):
    x = types.ModuleType('t')
    exec(compile(io.open(p, encoding='utf-8').read(), p, 'exec'), x.__dict__)
    return x.ITEMS
items = load('specs/spec_ky.py')
TARGET = [1,2,3,4,5,6,7,8,10,11,12,13,14,15,16]
for i in TARGET:
    it = items[i-1]
    print('='*90)
    print(f"#{i:02d} ans={it['ans']}  stem={it['stem']}")
    for j,(o,w) in enumerate(zip(it['opts'], it['why'])):
        print(f"  [{j}] OPT={o}")
        print(f"      WHY={w}")
