# -*- coding: utf-8 -*-
"""把 7 道「四个正确项」的多选题改写为 2/3 个正确项，使 X 型正确项个数呈 5×2 / 5×3 / 5×4 分布。
改写方式：把其中一个（或两个）原本正确的选项，换成与本考点相反的表述（答案随内容而变）。
"""
import json
from pathlib import Path

P = Path(r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch052\ALL_questions.json")

# topic -> [(旧选项文本, 新选项文本, 新选项理由)]
REWRITE = {
    "分期与特征综合": [
        ("前驱期症状多不典型", "前驱期即出现该病的特征性临床表现", "前驱期表现非特异，特征性表现出现在症状明显期。"),
        ("有感染后免疫是传染病基本特征之一", "感染后免疫不属于传染病的基本特征", "有感染后免疫是传染病四个基本特征之一。"),
    ],
    "乙肝血清学综合": [
        ("抗-HBe阳性多提示复制减弱", "抗-HBe 阳性提示病毒复制活跃、传染性强", "抗-HBe 阳性多提示复制减弱、传染性下降。"),
    ],
    "菌痢临床": [
        ("里急后重", "无明显里急后重", "急性菌痢常有里急后重，直肠刺激所致。"),
        ("左下腹压痛", "右下腹压痛最显著", "菌痢病变在乙状结肠、直肠，压痛多在左下腹。"),
    ],
    "伤寒诊治综合": [
        ("儿童宜选三代头孢", "儿童首选氟喹诺酮类", "儿童不宜用氟喹诺酮，宜选三代头孢。"),
    ],
    "疟疾治疗综合": [
        ("G6PD缺乏者伯氨喹慎用", "G6PD 缺乏者可放心足量使用伯氨喹", "G6PD 缺乏者用伯氨喹可致溶血，须慎用或禁用。"),
    ],
    "疟疾发作与并发症": [
        ("间日疟隔日发作", "间日疟每 72 小时发作一次", "间日疟约 48 小时发作一次，72 小时是三日疟。"),
        ("黑尿热属急性溶血", "黑尿热属免疫性血小板减少", "黑尿热是急性血管内溶血，与 G6PD 缺乏及抗疟药相关。"),
    ],
    "流脑脑脊液特点": [
        ("糖明显降低", "糖正常或升高", "流脑为化脓性脑膜炎，糖明显降低。"),
        ("氯化物降低", "氯化物正常", "流脑脑脊液氯化物降低。"),
    ],
}


def main():
    qs = json.load(open(P, encoding="utf-8"))
    hit = 0
    for q in qs:
        if q["type"] != "X" or q["topic"] not in REWRITE:
            continue
        for old, new, why in REWRITE[q["topic"]]:
            for o in q["options"]:
                if o["text"] == old and o["is_correct"]:
                    o["text"] = new
                    o["is_correct"] = False
                    hit += 1
            # 解析与逐选项理由同步
            lines = q["explanation"].split("\n")
            main = lines[0]
            new_lines = [main]
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                if old in ln:
                    new_lines.append(ln.split("：")[0] + "：" + why)
                else:
                    new_lines.append(ln)
            q["explanation"] = "\n".join(new_lines)
            for p in q["learning_value"]["per_option"]:
                if p["why"] and old in p["why"]:
                    p["why"] = why
                    p["truth"] = False
        corr = [o["label"] for o in q["options"] if o["is_correct"]]
        q["answer"] = "".join(sorted(corr))
        q["option_polarities"] = {o["label"]: ("true" if o["is_correct"] else "false") for o in q["options"]}
        for p in q["learning_value"]["per_option"]:
            p["truth"] = next(o["is_correct"] for o in q["options"] if o["label"] == p["label"])
            if p["truth"]:
                p["distractor_mechanism"] = None
    open(P, "w", encoding="utf-8").write(json.dumps(qs, ensure_ascii=False, indent=2))
    from collections import Counter
    xs = [q for q in qs if q["type"] == "X"]
    print("改写选项", hit, "| X 正确项个数分布", Counter(len(q["answer"]) for q in xs))
    print("X 答案组合", Counter(q["answer"] for q in xs))


if __name__ == "__main__":
    main()
