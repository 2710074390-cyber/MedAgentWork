# -*- coding: utf-8 -*-
import io, sys, types, json
sys.path.insert(0, '.')

def load(p):
    x = types.ModuleType('t')
    exec(compile(io.open(p, encoding='utf-8').read(), p, 'exec'), x.__dict__)
    return x.ITEMS

items = load('specs/spec_ky.py')
for i, it in enumerate(items, 1):
    uniq = len(set(it['why']))
    flag = '  <<< SHARED' if uniq < len(it['why']) else ''
    print(f"#{i:02d} ans={it['ans']} why={uniq}/{len(it['why'])} | {it['stem'][:36]}{flag}")
