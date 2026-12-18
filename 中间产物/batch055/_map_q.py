# -*- coding: utf-8 -*-
import io, sys, types, json
sys.path.insert(0, '.')
import build_bank

def load(p):
    x = types.ModuleType('t')
    exec(compile(io.open(p, encoding='utf-8').read(), p, 'exec'), x.__dict__)
    return x.ITEMS

items = load('specs/spec_ky.py')
build_bank.build(None, out_name='_tmp_map.json')
bank = json.load(open('_tmp_map.json', encoding='utf-8'))
stems = {it['stem']: i for i, it in enumerate(items, 1)}
for q in bank:
    idx = stems.get(q['stem'])
    if idx:
        print(f"{q['id']}  spec#{idx:02d}  ans={q['answer']}  {q['stem'][:34]}")
