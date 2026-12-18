# -*- coding: utf-8 -*-
"""把 Q119/Q120（与 Q110/Q111 完全重题）改写为「反向 A1」题，消除重复题干。"""
import json
from pathlib import Path

BANK = Path(r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch052\ALL_questions.json")
qs = json.loads(BANK.read_text(encoding="utf-8"))
by_id = {q["id"]: q for q in qs}

def apply(qid, stem, opts, answer, expl):
    q = by_id[qid]
    q["stem"] = stem
    q["polarity"] = "negative"
    for o in q["options"]:
        o["text"] = opts[o["label"]]["t"]
        o["is_correct"] = o["label"] == answer
    q["answer"] = answer
    q["option_polarities"] = {k: ("true" if k == answer else "false") for k in "ABCDE"}
    q["explanation"] = expl
    return q

apply(
    "batch052-Q119",
    "关于流行性乙型脑炎的传播媒介，下列叙述错误的是",
    {"A": {"t": "三带喙库蚊是主要传播媒介"},
     "B": {"t": "蚊可经卵传代而长期保存病毒"},
     "C": {"t": "中华按蚊是主要传播媒介"},
     "D": {"t": "伊蚊亦可携带乙脑病毒"},
     "E": {"t": "流行高峰与蚊媒密度一致"}},
    "C",
    "乙脑为蚊媒传染病，三带喙库蚊带病毒率最高，是主要传播媒介；蚊可经卵传代长期保存病毒，"
    "伊蚊等亦可带毒，发病高峰随蚊媒密度升高而出现。中华按蚊是疟疾、丝虫病的媒介，不是乙脑主要媒介。"
    "\nA：三带喙库蚊是乙脑主要传播媒介，叙述正确。"
    "\nB：蚊可经卵传代长期保存病毒，是乙脑越冬机制之一，叙述正确。"
    "\nC：中华按蚊主要传播疟疾、丝虫病，不是乙脑主要媒介，叙述错误，为本题答案。"
    "\nD：伊蚊亦可携带乙脑病毒，叙述正确。"
    "\nE：乙脑流行高峰与蚊媒密度升高一致，叙述正确。",
)
apply(
    "batch052-Q120",
    "关于流行性乙型脑炎的传染源，下列叙述错误的是",
    {"A": {"t": "猪尤其幼猪是主要传染源"},
     "B": {"t": "患者病毒血症短暂，传染源意义有限"},
     "C": {"t": "隐性感染者是主要传染源"},
     "D": {"t": "幼猪更新率高，利于病毒扩增"},
     "E": {"t": "猪的感染率与当地蚊媒密度相关"}},
    "C",
    "乙脑主要传染源是猪尤其幼猪：其病毒血症时间长、血中病毒滴度高，且更新率高，是病毒扩增的重要环节；"
    "患者与隐性感染者病毒血症短暂、滴度低，作为传染源意义有限。"
    "\nA：猪尤其幼猪是乙脑主要传染源，叙述正确。"
    "\nB：患者病毒血症短暂，传染源意义有限，叙述正确。"
    "\nC：隐性感染者病毒血症短、滴度低，不是主要传染源，叙述错误，为本题答案。"
    "\nD：幼猪更新率高，利于病毒扩增，叙述正确。"
    "\nE：猪的感染率随当地蚊媒密度升高而升高，叙述正确。",
)

BANK.write_text(json.dumps(qs, ensure_ascii=False, indent=2), encoding="utf-8")
print("rewritten Q119/Q120; duplicate stems now:",
      sum(1 for s, c in __import__("collections").Counter(x["stem"].strip() for x in qs).items() if c > 1))
