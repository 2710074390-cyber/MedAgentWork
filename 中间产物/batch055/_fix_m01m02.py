# -*- coding: utf-8 -*-
"""修 batch055 三处质量问题：弱锚点（主题词当引文）与 why 少于 20 字。"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
p2 = HERE / 'specs' / 'spec_m02.py'
s = p2.read_text(encoding='utf-8')
pairs = [
    ('q="滤泡旁C细胞", p=240',
     'q="髓样癌 来源于滤泡旁细胞（C 细胞），可分泌降钙素", p=237'),
    ('q="乳腺纤维瘤", p=247',
     'q="纤维腺瘤是青年女性常见的乳房良性肿瘤", p=247'),
    ('"老年人甲状腺结节恶性风险相对低于儿童。"',
     '"老年人甲状腺结节恶性风险相对低于儿童，但题干问的是最应警惕恶性的年龄段，故本项不选。"'),
    ('"小肠瘘可造成钙吸收障碍，导致低钙血症。"',
     '"小肠瘘可造成钙吸收障碍、导致低钙血症，属于题干所问范围内的情况，故本项不选。"'),
]
for old, new in pairs:
    n = s.count(old)
    s = s.replace(old, new)
    print(f'm02 {n}x {old[:16]}')
p2.write_text(s, encoding='utf-8')

p1 = HERE / 'specs' / 'spec_m01.py'
t = p1.read_text(encoding='utf-8')
old = '"胸上段食管癌的发生率也明显低于胸中段。"'
new = '"胸上段食管癌的发生率明显低于胸中段，本题问的是最多见部位，故本项不选。"'
print('m01', t.count(old), 'x')
p1.write_text(t.replace(old, new), encoding='utf-8')