# -*- coding: utf-8 -*-
import io, json, types, re
def load(p):
    x=types.ModuleType('t'); exec(compile(io.open(p,encoding='utf-8').read(),p,'exec'),x.__dict__); return x.ITEMS
it=load('specs/spec_ky.py')

src={}
for line in io.open('../../question_bank/real_questions/kaoyan_items.jsonl',encoding='utf-8'):
    d=json.loads(line); src[d['source_id']]=d

def norm(s): return re.sub(r'[\s，。；：、,.;:!?！？\"\'“”‘’（）()【】\[\]《》<>·\-—–…～~]+','',s or '')

rows=[]
for i,q in enumerate(it,1):
    gs=q['ko']['source_id']
    s=src.get(gs,{})
    s_opts=s.get('options',[])
    # 选项顺序是否与源库一致（按规范化文本比对）
    order_match = (len(s_opts)==len(q['opts'])) and all(norm(a)==norm(b) for a,b in zip(q['opts'],s_opts))
    # 源库答案字母 -> 文本
    s_ans=s.get('answer','')
    rows.append(dict(idx=i, gs=gs, stem=q['stem'], opts=q['opts'], ans=q['ans'],
        src_ans=s_ans, order_match=order_match, src_opts=s_opts,
        exp=q['exp'], take=q['take']))
io.open('_diag_ans.json','w',encoding='utf-8').write(json.dumps(rows,ensure_ascii=False,indent=1))
for r in rows:
    print('#%02d %s ans=%s src=%s order=%s'%(r['idx'],r['gs'],r['ans'],r['src_ans'],r['order_match']))
