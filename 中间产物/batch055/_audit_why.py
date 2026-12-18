# -*- coding: utf-8 -*-
import io, re, sys, types
sys.path.insert(0, '.')

def load(p):
    x = types.ModuleType('t')
    exec(compile(io.open(p, encoding='utf-8').read(), p, 'exec'), x.__dict__)
    return x.ITEMS

cur = load('specs/spec_ky.py')
base = load('specs/spec_ky.py.bak3')  # 本轮改动前基准
TARGET = [1,2,3,4,5,6,7,8,10,11,12,13,14,15,16]
FIELDS = ['ans','opts','take','exp','q','p','b','d','kp','tp','mi','mech','ko']
bad = []

for i,(a,b) in enumerate(zip(cur,base),1):
    for f in FIELDS:
        if a[f] != b[f]:
            bad.append(f'非why字段被改 #{i} {f}')
    if i in TARGET:
        if a['why'] == b['why']:
            bad.append(f'目标题 why 未改 #{i}')
    else:
        if a['why'] != b['why']:
            bad.append(f'非目标题 why 被改 #{i}')

print('=== 15 题 why 唯一性 / 长度 / 通用句 / 字母指代 ===')
for i in TARGET:
    it = cur[i-1]
    wh = it['why']
    uniq = len(set(wh))
    short = [w for w in wh if len(w) < 20]
    generic = [w for w in wh if '本身符合教材' in w]
    letter = [w for w in wh if re.search(r'[A-E]\s*项', w)]
    dup = [w for w in wh if wh.count(w) > 1]
    print(f"#{i:02d} 唯一={uniq}/{len(wh)} 短={len(short)} 通用句={len(generic)} 字母指代={len(letter)} 重复={len(dup)}")
    for w in short+generic+letter+dup:
        bad.append(f'#{i}: {w}')

print('越界/问题:', len(bad))
for x in bad[:30]:
    print(' ', x)

shared = [(i, len(set(it['why'])), len(it['why'])) for i,it in enumerate(cur,1) if len(set(it['why']))<len(it['why'])]
print('仍共用 why 的题:', shared)
