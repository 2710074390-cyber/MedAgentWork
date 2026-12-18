p='specs/spec_m02.py'
s=open(p,encoding='utf-8').read()
# 删除 2005-086 整条
start=s.find('    dict(t="A1", stem="在判断甲状腺结节良、恶性时')
end=s.find('    dict(t="A1", stem="甲状腺次全切除术后', start)
assert start>0 and end>start
s=s[:start]+s[end:]
# 删除 2002-082 整条
start=s.find('    dict(t="A1", stem="甲状腺次全切除术后,病人出现手足抽搐发作时')
end=s.find('    dict(t="A1", stem="甲状腺单发结节最应警惕恶性的年龄段为', start)
assert start>0 and end>start
s=s[:start]+s[end:]
# 在 2000-083 前插入 1999-085
ins='''    dict(t="A1", stem="女性,30岁,妊娠6周发生甲状腺机能亢进,甲状腺肿大伴有局部压迫症状,选择下列哪项治疗最恰当?", opts=[
        "不终止妊娠,手术治疗", "服用抗甲状腺药物", "终止妊娠后服用抗甲状腺药物",
        "终止妊娠后行手术治疗", "终止妊娠后行碘-131治疗"],
        ans="A", why=[
            "妊娠早、中期甲亢伴气管压迫者可在不终止妊娠的情况下手术，解除压迫，本项最恰当。",
            "单纯抗甲状腺药物不能解除甲状腺肿大所致的气管压迫，有窒息风险。",
            "有气管压迫时需手术，不必先终止妊娠再服药，本项延误处理。",
            "妊娠早中期可以手术，无须终止妊娠，本项处理过度。",
            "妊娠期禁用碘-131治疗，且本例无须终止妊娠，本项错误。"],
        exp="任何甲状腺疾病出现气管压迫均需手术；妊娠早、中期甲亢可在不终止妊娠的情况下手术。",
        take="妊娠甲亢伴压迫：不终止妊娠，直接手术。", tp="妊娠期甲亢处理", kp=17,
        q="手术治疗", p=237, b="应用", d="L4", mi=1,
        ko={"gs_id": "GS-1999-085", "source_id": "GS-1999-085", "year": 1999, "question_no": 85,
            "question_type": "A1", "mode": "原题", "answer_confidence": "high",
            "license": "public_noncommercial", "family": "kaoyan"},
        mech=["adjacent_concept", "timing_error", "overgeneralization", "direction_error"]),

'''
anchor='    dict(t="A1", stem="甲状腺单发结节最应警惕恶性的年龄段为'
s=s.replace(anchor, ins+anchor,1)
# 修复 Q040 选项长度
s=s.replace('"癌肿侵犯Cooper韧带", "癌肿阻塞皮下淋巴管", "癌肿侵犯乳头乳晕", "乳腺囊性增生病", "急性乳腺炎"]',
            '"癌肿侵犯Cooper韧带致其缩短", "癌肿阻塞皮下淋巴管致回流受阻", "癌肿侵犯乳头乳晕致乳头内陷", "乳腺囊性增生病伴多发结节", "急性乳腺炎伴红肿热痛"]')
open(p,'w',encoding='utf-8').write(s)
print('patched m02')
