# -*- coding: utf-8 -*-
import io, json, types, re
def load(p):
    x=types.ModuleType('t'); exec(compile(io.open(p,encoding='utf-8').read(),p,'exec'),x.__dict__); return x.ITEMS
it=load('specs/spec_ky.py')
src={}
for line in io.open('../../question_bank/real_questions/kaoyan_items.jsonl',encoding='utf-8'):
    d=json.loads(line); src[d['source_id']]=d
def norm(s):
    return re.sub(r'[\s，。；：、,.;:!?！？\"\'“”‘’（）()【】\[\]《》<>·\-—–…～~]+','',s or '')
for i,q in enumerate(it,1):
    s=src[q['ko']['source_id']]
    if len(s['options'])!=len(q['opts']) or any(norm(a)!=norm(b) for a,b in zip(q['opts'],s['options'])):
        la=s['answer'][0] if s['answer'] else ''
        si=ord(la)-65
        src_text=s['options'][si] if 0<=si<len(s['options']) else '?'
        spec_text=q['opts'][ord(q['ans'][0])-65]
        match=norm(src_text)==norm(spec_text)
        print('#%02d %s srcAns=%s 源选项=%s || specAns=%s 现选项=%s 一致=%s'%(
            i,q['ko']['source_id'],s['answer'],src_text,q['ans'],spec_text,match))
