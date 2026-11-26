# -*- coding: utf-8 -*-
"""重建 Q119/Q120 的 learning_value + explanation（反向题，真干扰项带锚点）。"""
import json
from pathlib import Path

BANK = Path(r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch052\ALL_questions.json")
qs = json.loads(BANK.read_text(encoding="utf-8"))
by_id = {q["id"]: q for q in qs}

MC_MEDIA = ("MC-INF-M04-01", "混淆乙脑媒介（三带喙库蚊）与其他蚊种或传播途径")
MC_SRC = ("MC-INF-M04-02", "混淆乙脑传染源（猪/幼猪）与患者或储存宿主")
ANCHOR_MEDIA = "库蚊、伊蚊和按蚊的幼虫均在水中发育"
ANCHOR_SRC = "猪是乙脑病毒的主要储存宿主和传染源"

SPEC = {
    "batch052-Q119": {
        "answer": "C",
        "stem": "关于流行性乙型脑炎的传播媒介，下列叙述错误的是",
        "opts": {
            "A": ("三带喙库蚊是主要传播媒介", True, None, ANCHOR_MEDIA),
            "B": ("蚊可经卵传代而长期保存病毒", True, None, ANCHOR_MEDIA),
            "C": ("中华按蚊是主要传播媒介", False, MC_MEDIA, None),
            "D": ("伊蚊亦可携带乙脑病毒", True, None, ANCHOR_MEDIA),
            "E": ("流行高峰与蚊媒密度一致", True, None, ANCHOR_MEDIA),
        },
        "why": {
            "A": "三带喙库蚊带病毒率最高，是乙脑主要传播媒介，叙述正确。",
            "B": "蚊可经卵传代长期保存病毒，为乙脑越冬与续发机制，叙述正确。",
            "C": "中华按蚊主要传播疟疾、丝虫病，不是乙脑主要媒介，叙述错误，为本题答案。",
            "D": "伊蚊亦可携带乙脑病毒并参与局部传播，叙述正确。",
            "E": "乙脑发病高峰随蚊媒密度升高而出现，与蚊媒密度一致，叙述正确。",
        },
        "rationale": ("乙脑为蚊媒传染病，三带喙库蚊带病毒率最高，是主要传播媒介；蚊可经卵传代长期保存病毒，"
                      "伊蚊等亦可带毒，发病高峰随蚊媒密度升高而出现。中华按蚊是疟疾、丝虫病的媒介，不是乙脑主要媒介。"),
        "takeaway": "反选乙脑媒介：抓「按蚊传疟疾」这条错项；三带喙库蚊才是乙脑媒介，蚊还能经卵传代存毒。",
        "quote": "库蚊、伊蚊和按蚊的幼虫均在水中发育",
        "answer_evidence": ("乙型脑炎病毒主要通过蚊虫叮咬传播，三带喙库蚊是主要传播媒介，带病毒率最高；"
                            "蚊可经卵传代长期保存病毒。中华按蚊为疟疾、丝虫病的媒介。"),
    },
    "batch052-Q120": {
        "answer": "C",
        "stem": "关于流行性乙型脑炎的传染源，下列叙述错误的是",
        "opts": {
            "A": ("猪尤其幼猪是主要传染源", True, None, ANCHOR_SRC),
            "B": ("患者病毒血症短暂，传染源意义有限", True, None, ANCHOR_SRC),
            "C": ("隐性感染者是主要传染源", False, MC_SRC, None),
            "D": ("幼猪更新率高，利于病毒扩增", True, None, ANCHOR_SRC),
            "E": ("猪的感染率与当地蚊媒密度相关", True, None, ANCHOR_SRC),
        },
        "why": {
            "A": "猪尤其幼猪病毒血症时间长、滴度高，是乙脑主要传染源，叙述正确。",
            "B": "患者病毒血症短暂、滴度低，作为传染源意义有限，叙述正确。",
            "C": "隐性感染者病毒血症短、滴度低，不是主要传染源，叙述错误，为本题答案。",
            "D": "幼猪更新率高，利于病毒持续扩增，叙述正确。",
            "E": "猪的感染率随当地蚊媒密度升高而升高，叙述正确。",
        },
        "rationale": ("乙脑主要传染源是猪尤其幼猪：病毒血症时间长、血中病毒滴度高，且更新率高，是病毒扩增的重要环节；"
                      "患者与隐性感染者病毒血症短暂、滴度低，作为传染源意义有限。"),
        "takeaway": "反选乙脑传染源：抓「隐性感染者是主要传染源」这条错项；猪（幼猪）才是主要传染源。",
        "quote": "猪是乙脑病毒的主要储存宿主和传染源",
        "answer_evidence": ("猪是乙型脑炎病毒的主要储存宿主和传染源，尤其幼猪感染率高、病毒血症滴度高；"
                            "患者和隐性感染者病毒血症短暂，传染源意义有限。"),
    },
}

for qid, spec in SPEC.items():
    q = by_id[qid]
    q["stem"] = spec["stem"]
    q["polarity"] = "negative"
    q["answer"] = spec["answer"]
    per = []
    lines = []
    for lab in "ABCDE":
        text, truth, mc, anchor = spec["opts"][lab]
        for o in q["options"]:
            if o["label"] == lab:
                o["text"] = text
                o["is_correct"] = lab == spec["answer"]
        entry = {"label": lab, "truth": truth, "why": spec["why"][lab]}
        if truth and lab != spec["answer"]:
            entry["source_anchor"] = anchor
        else:
            entry["source_anchor"] = anchor
        if not truth:
            entry["misconception_id"], entry["misconception"] = mc
            entry["distractor_mechanism"] = "adjacent_concept" if qid.endswith("119") else "mechanism_confusion"
        else:
            entry["distractor_mechanism"] = None
        per.append(entry)
        lines.append(f"{lab}：{spec['why'][lab]}")
    q["option_polarities"] = {lab: ("true" if lab == spec["answer"] else "false") for lab in "ABCDE"}
    q["explanation"] = spec["rationale"] + "\n" + "\n".join(lines)
    lv = q.get("learning_value") or {}
    lv.update({
        "correct_rationale": spec["rationale"],
        "per_option": per,
        "key_takeaway": spec["takeaway"],
        "source_quote": spec["quote"],
        "answer_evidence": spec["answer_evidence"],
    })
    q["learning_value"] = lv

BANK.write_text(json.dumps(qs, ensure_ascii=False, indent=2), encoding="utf-8")
print("Q119/Q120 rebuilt")
