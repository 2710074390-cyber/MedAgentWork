# -*- coding: utf-8 -*-
from pathlib import Path
p = Path(__file__).resolve().parent / 'specs' / 'spec_m02.py'
s = p.read_text(encoding='utf-8')
if 'Chvostek 征阳性' in s:
    print('already appended')
    raise SystemExit
item = '''    dict(t="A2", stem="女，48岁。甲状腺乳头状癌行甲状腺全切除加中央区淋巴结清扫，术后第2天出现口周及双手指端针刺样麻木，继而双手搐搦。查体：Chvostek 征阳性。最可能的原因是", opts=[
        "术中误切或挫伤甲状旁腺致血钙降低", "一侧喉返神经损伤致声带麻痹", "喉上神经内支损伤致饮水呛咳",
        "甲状腺危象的早期表现", "切口内出血压迫气管"],
        ans="A", why=[
            "甲状腺全切时误切或挫伤甲状旁腺、损伤其血供，术后1～3天出现低钙血症，表现为肢端与口周麻木、手足搐搦、Chvostek 征阳性，与本例完全吻合。",
            "喉返神经损伤表现为声音嘶哑，不出现口周麻木与手足搐搦，Chvostek 征也不阳性。",
            "喉上神经内支损伤表现为进食饮水时误咽呛咳，与低钙引起的手足搐搦无关。",
            "甲状腺危象多在术后12～36小时出现高热、脉快及神经循环消化系统紊乱，不以手足搐搦为首发。",
            "切口内出血压迫气管表现为进行性呼吸困难、颈部肿胀，与本例的麻木搐搦不同。"],
        exp="甲状腺全切或次全切时误切、挫伤甲状旁腺或损伤其血供，可致甲状旁腺功能减退、术后低钙血症；症状多在术后1～3天出现，轻者肢端与口周麻木，重者手足持续性痉挛，Chvostek 征阳性。",
        take="甲状腺术后1～3天手足搐搦，先想甲状旁腺。", tp="甲状旁腺损伤与低钙血症", kp=18,
        q="手术时误切或挫伤甲状旁腺、血供受损等均可引起甲状旁腺功能减退", p=236, b="应用", d="L3", mi=2,
        mech=["adjacent_concept", "similar_presentation", "adjacent_concept", "timing_error"]),

'''
body = s.rstrip()
i = body.rfind(']')
s = body[:i] + item + ']\n'
p.write_text(s, encoding='utf-8')
print('appended')