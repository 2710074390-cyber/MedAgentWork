# -*- coding: utf-8 -*-
"""快速核验附录要用的教材事实原句是否真实存在于教材 TXT。"""
import re, sys
from pathlib import Path

BASE = Path(r'C:\Users\38063\Desktop\MedAgentWork')
TXT = BASE / '输入素材' / '大四上' / '外科学' / '外科学_第10版_v1.txt'
NORM = re.compile(r"[\s，。；：、,.;:!?！？\"'“”‘’（）()【】\[\]《》<>·\-—–…～~]+")
raw = TXT.read_text(encoding='utf-8', errors='replace')
full = NORM.sub('', raw)

QUOTES = [
    '肋骨骨折多发生于第4～7肋',
    '食管癌以胸中段较多见',
    '胸腺瘤、畸胎瘤和甲状腺肿多位于前纵隔',
    '神经源性肿瘤多位于后纵隔',
    '10%葡萄糖酸钙溶液10～20ml缓慢静脉推注',
    '骨筋膜室内压超过30mmHg',
    '多发生于术后1～3天',
    '20%甘露醇',
    '多在术后12～36小时',
    '脊髓休克',
    '无痛性肉眼血尿',
    '血尿、疼痛和肿块',
    '尿频、尿急、尿痛',
    '排尿困难是前列腺增生最重要的症状',
    '最常见的致病菌是大肠埃希菌',
    '以胆囊管、肝总管和肝下缘构成的三角',
    '我国以胆道疾病为主要病因',
    '血清淀粉酶',
    '癌肿位于直肠后壁',
    '内痔',
    '肛裂三联征',
    '转移性右下腹痛',
]

for q in QUOTES:
    qn = NORM.sub('', q)
    i = full.find(qn)
    print(('OK   ' if i >= 0 else 'MISS ') + q, '' if i < 0 else '')