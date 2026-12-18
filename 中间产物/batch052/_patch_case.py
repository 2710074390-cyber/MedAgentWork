# -*- coding: utf-8 -*-
"""案例题正确项个数打散（8 道 3 正确项 → 2 正确项），并补齐多选项的 distractor_mechanism 字段。"""
import json
from pathlib import Path
from collections import Counter

P = Path(r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch052\ALL_questions.json")

CASE_REWRITE = {
    "疫情报告处置": ("须对密切接触者进行检疫", "密切接触者无需任何检疫或医学观察", "霍乱为甲类传染病，密切接触者须检疫或医学观察。"),
    "流行环节分析": ("带菌者", "带菌者不排出病原体、无传染性", "带菌者能排出病原体，是重要传染源。"),
    "肝衰竭处置": ("纠正凝血功能障碍", "常规大剂量使用糖皮质激素抗炎", "肝衰竭不常规用大剂量激素，应按指征纠正凝血异常等综合治疗。"),
    "肝衰竭分型与抗病毒": ("应尽早使用强效核苷类似物抗病毒", "应待肝功能自行恢复后再考虑抗病毒", "HBV 相关肝衰竭应尽早抗病毒，等待恢复会延误病情。"),
    "乙肝血清学解读": ("符合抗病毒治疗指征", "HBV DNA 高载量本身不构成抗病毒指征", "高载量伴活动性肝病即符合抗病毒指征。"),
    "艾滋病期综合处置": ("启动抗逆转录病毒治疗", "暂缓 ART 直至所有感染完全控制", "应尽早启动 ART，不必等感染完全控制。"),
    "PCP治疗与ART时机": ("CD4<200/μl 时应进行 PCP 预防", "CD4 高于 500/μl 时才需 PCP 预防", "CD4<200/μl 是 PCP 预防指征。"),
    "诊断与分期": ("CD4<200支持艾滋病期判定", "CD4 低于 500/μl 即判定为艾滋病期", "艾滋病期判定看 CD4<200/μl 或出现指征性疾病。"),
}


def fix_mechanism(q):
    mech = "polarity_flip"
    donor = next((p for p in q["learning_value"]["per_option"] if not p["truth"] and p.get("misconception_id")), None)
    if donor and donor.get("distractor_mechanism"):
        mech = donor["distractor_mechanism"]
    for p in q["learning_value"]["per_option"]:
        if not p["truth"] and not p.get("distractor_mechanism"):
            p["distractor_mechanism"] = mech
            p.setdefault("misconception_id", donor["misconception_id"] if donor else "MC-INF-X-01")
            p.setdefault("misconception", donor["misconception"] if donor else "多选正确项个数与组合判断错误")


def main():
    qs = json.load(open(P, encoding="utf-8"))
    changed = 0
    for q in qs:
        if q["type"] == "案例" and q["topic"] in CASE_REWRITE:
            old, new, why = CASE_REWRITE[q["topic"]]
            for o in q["options"]:
                if o["text"] == old and o["is_correct"]:
                    o["text"] = new
                    o["is_correct"] = False
                    changed += 1
            lines = q["explanation"].split("\n")
            out = [lines[0]]
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                out.append(ln.split("：")[0] + "：" + why if old in ln else ln)
            q["explanation"] = "\n".join(out)
            for p in q["learning_value"]["per_option"]:
                if p["why"] and old in p["why"]:
                    p["why"] = why
                    p["truth"] = False
        if q["type"] in ("X", "案例"):
            corr = [o["label"] for o in q["options"] if o["is_correct"]]
            q["answer"] = "".join(sorted(corr))
            q["option_polarities"] = {o["label"]: ("true" if o["is_correct"] else "false") for o in q["options"]}
            for p in q["learning_value"]["per_option"]:
                p["truth"] = next(o["is_correct"] for o in q["options"] if o["label"] == p["label"])
                if p["truth"]:
                    p["distractor_mechanism"] = None
            fix_mechanism(q)
    open(P, "w", encoding="utf-8").write(json.dumps(qs, ensure_ascii=False, indent=2))
    multi = [q for q in qs if q["type"] in ("X", "案例")]
    print("案例改写", changed, "| 多选正确项个数分布", Counter(len(q["answer"]) for q in multi), "| 总数", len(multi))


if __name__ == "__main__":
    main()
