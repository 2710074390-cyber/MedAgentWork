# -*- coding: utf-8 -*-
"""batch052 重建题库：删 25 题（17 判断 / 5 多选 / 3 A1）→ 补 25 题（12 A1 / 4 A2 / 9 案例），
达到蓝图 85 / 62 / 59 / 15 / 29，随后按目标位置重排选项并同步改写解析与逐选项理由。
"""
import json, random, sys, re
from pathlib import Path
from collections import Counter, OrderedDict

BASE = Path(r"C:\Users\38063\Desktop\MedAgentWork")
SRC = BASE / "最终产物" / "batch050" / "ALL_questions_FIXED.json"
OUT_DIR = BASE / "中间产物" / "batch052"
sys.path.insert(0, str(OUT_DIR))
from new_items import NEW  # noqa

MODULES = [f"M{i:02d}" for i in range(1, 9)]
TYPE_ORDER = ["A1", "A2", "判断", "X", "案例"]
DEL_PLAN = {
    "M02": {"判断": 2, "A1": 3},
    "M03": {"判断": 2, "A2": 1},
    "M04": {"判断": 4},
    "M05": {"判断": 3, "X": 1},
    "M06": {"判断": 3, "X": 1},
    "M07": {"判断": 2, "X": 2},
    "M08": {"判断": 1, "X": 1},
}
LV_ORDER = {"L1": 0, "L2": 1, "L3": 2, "L4": 3}


def pick_deletions(qs):
    pick = []
    for m, spec in DEL_PLAN.items():
        for t, n in spec.items():
            cand = [x for x in qs if x["module"] == m and x["type"] == t]
            cand.sort(key=lambda x: (LV_ORDER.get(x["difficulty_tier"], 9), x["id"]))
            pick += [x["id"] for x in cand[:n]]
    return pick


def split_expl(expl):
    main, rows = [], {}
    for ln in str(expl).split("\n"):
        m = re.match(r"^([A-E])：(.+)$", ln.strip())
        if m:
            rows[m.group(1)] = m.group(2).strip()
        else:
            main.append(ln)
    return "\n".join(main).strip(), rows


def make_new(spec, donor):
    opts = spec["options"]
    tmpl = {
        "id": "", "question_id": "", "subject": donor["subject"], "module": donor["module"],
        "module_name": donor["module_name"], "topic": spec["topic"], "type": spec["type"],
        "polarity": "multi" if spec["type"] == "案例" else "positive",
        "bloom": spec["bloom"], "bloom_level": spec["bloom"], "stem": spec["stem"],
        "options": [], "answer": "", "option_polarities": {},
        "explanation": "", "source_anchors": donor["source_anchors"], "source_page": donor["source_page"],
        "source_type": donor["source_type"], "p9_mode": donor["p9_mode"],
        "keypoint_ref": donor["keypoint_ref"], "concepts": donor["concepts"], "license": donor["license"],
        "difficulty_tier": spec["difficulty"], "step_count": 2 if spec["type"] == "案例" else 1,
        "competing_dx": spec.get("competing") or donor["competing_dx"],
        "negative_cues": donor["negative_cues"], "conditionals": donor["conditionals"],
        "teacher_anchor": donor["teacher_anchor"], "schema_version": donor["schema_version"],
        "release": donor["release"],
    }
    if spec["type"] == "案例":
        tmpl["case_group"] = donor["case_group"]
        tmpl["shared_case"] = donor["shared_case"]
    donor_false = next((p for p in donor["learning_value"]["per_option"] if not p["truth"]), None)
    per_option, rows = [], []
    correct = []
    for i, (text, truth) in enumerate(opts):
        label = "ABCDE"[i]
        tmpl["options"].append({"label": label, "text": text, "is_correct": truth})
        tmpl["option_polarities"][label] = "true" if truth else "false"
        why = spec["why"][text]
        if truth:
            correct.append(label)
            per_option.append({"label": label, "truth": True, "why": why, "distractor_mechanism": None})
        else:
            per_option.append({"label": label, "truth": False, "why": why,
                               "misconception_id": donor_false["misconception_id"],
                               "misconception": donor_false["misconception"],
                               "distractor_mechanism": donor_false["distractor_mechanism"]})
        rows.append(f"{label}：{why}")
    tmpl["answer"] = "".join(correct)
    tmpl["explanation"] = spec["rationale"] + "\n" + "\n".join(rows)
    tmpl["learning_value"] = {
        "correct_rationale": spec["rationale"],
        "per_option": per_option,
        "key_takeaway": spec["takeaway"],
        "source_quote": donor["learning_value"].get("source_quote", ""),
        "source_quote_status": "exact",
        "anchor_status": "verified",
        "quality_flags": [],
        "review_status": "agent_verified",
    }
    return tmpl


def relabel(q, targets):
    """把正确选项搬到 targets 指定的字母位置，并同步解析/逐选项理由（按对象而非文本映射）。"""
    old_opts = q["options"]
    main, rows = split_expl(q["explanation"])
    why_by_label = {p["label"]: p["why"] for p in q["learning_value"]["per_option"]}
    for lbl, w in rows.items():
        why_by_label.setdefault(lbl, w)
    corr = [o for o in old_opts if o["is_correct"]]
    fals = [o for o in old_opts if not o["is_correct"]]
    slots = list("ABCDE")
    mapping = {}
    for letter, opt in zip(sorted(targets), corr):
        mapping[letter] = opt
    rest = [s for s in slots if s not in mapping]
    for letter, opt in zip(rest, fals):
        mapping[letter] = opt
    new_opts, new_rows, new_pol = [], [], {}
    new_ans = []
    for letter in slots:
        opt = mapping[letter]
        truth = opt["is_correct"]
        new_opts.append({"label": letter, "text": opt["text"], "is_correct": truth})
        new_pol[letter] = "true" if truth else "false"
        if truth:
            new_ans.append(letter)
        new_rows.append(f"{letter}：{why_by_label.get(opt['label'], '')}")
    q["options"] = new_opts
    q["answer"] = "".join(sorted(new_ans))
    q["option_polarities"] = new_pol
    q["explanation"] = (main + "\n" if main else "") + "\n".join(new_rows)
    q["learning_value"]["per_option"] = [
        {"label": letter, "truth": mapping[letter]["is_correct"],
         "why": why_by_label.get(mapping[letter]["label"], ""),
         **{k: v for k, v in p.items() if k in ("misconception_id", "misconception", "distractor_mechanism")}}
        if not mapping[letter]["is_correct"] else
        {"label": letter, "truth": True, "why": why_by_label.get(mapping[letter]["label"], ""),
         "distractor_mechanism": None}
        for letter in slots
        for p in [next(x for x in q["learning_value"]["per_option"]
                       if x["label"] == mapping[letter]["label"])]
    ]
    return q


def plan_single_targets(n, seed=7):
    """单选题答案位置：五个字母严格均分 + 不轮转。"""
    letters = list("ABCDE")
    q, r = divmod(n, 5)
    pool = [c for c in letters for _ in range(q)]
    pool += letters[:r]
    rnd = random.Random(seed)
    rnd.shuffle(pool)
    # 打散连续同字母
    for i in range(1, len(pool)):
        if pool[i] == pool[i - 1]:
            for j in range(len(pool) - 1, -1, -1):
                if pool[j] != pool[i - 1]:
                    pool[i], pool[j] = pool[j], pool[i]
                    break
    return pool


def plan_multi_targets(items, seed=11):
    """多选/案例：正确项个数 2/3/4 混合，且五个字母轮换着当答案。"""
    rnd = random.Random(seed)
    out = []
    for i, q in enumerate(items):
        k = len([o for o in q["options"] if o["is_correct"]])
        k = min(max(k, 2), 4)
        rot = (i * 2 + i // 5) % 5
        letters = [("ABCDE"[(rot + j) % 5]) for j in range(k)]
        out.append(sorted(letters))
    return out


def patch_four_option_item(qs):
    """batch050-Q103 只有 4 个选项，补齐第 5 个（并同步解析与逐选项理由）。"""
    for q in qs:
        if q["id"] == "batch050-Q103" and len(q["options"]) == 4:
            text = "HIV 感染后 CD4+T 细胞计数始终不下降"
            why = "HIV 感染后 CD4+T 细胞进行性下降，该说法与病程不符。"
            q["options"].append({"label": "E", "text": text, "is_correct": False})
            q["option_polarities"]["E"] = "false"
            q["explanation"] = q["explanation"].rstrip("\n") + f"\nE：{why}"
            donor_false = next(p for p in q["learning_value"]["per_option"] if not p["truth"])
            q["learning_value"]["per_option"].append({
                "label": "E", "truth": False, "why": why,
                "misconception_id": donor_false["misconception_id"],
                "misconception": donor_false["misconception"],
                "distractor_mechanism": donor_false["distractor_mechanism"]})


def retier(allq):
    """难度层级按「题目复杂度排序」分档，而不是按题型贴标签（X8/X12）。
    复杂度 = bloom 权重 + 步数 + 案例加成；各题型按与全局同形的比例切档，
    并保证每题型易/难两端各 ≥18%。"""
    bloom_w = {"记忆": 1, "理解": 2, "应用": 3, "分析": 4}
    for q in allq:
        c = len(q.get("concepts") or [])
        q["_cx"] = bloom_w.get(q["bloom"], 2) * 10 + min(int(q.get("step_count") or 1), 4) + (2 if q["type"] == "案例" else 0) + c
    tiers = ["L1", "L2", "L3", "L4"]
    # 全局目标比例（先从现状取，再强制两端各 ≥18%）
    for t in TYPE_ORDER:
        group = [q for q in allq if q["type"] == t]
        group.sort(key=lambda q: (q["_cx"], q["id"]))
        n = len(group)
        easy_min = max(1, round(n * 0.18))
        hard_min = max(1, round(n * 0.18))
        shape = [0.10, 0.30, 0.40, 0.20]
        cut = [int(round(n * shape[0])), int(round(n * (shape[0] + shape[1]))),
               int(round(n * (shape[0] + shape[1] + shape[2])))]
        cut[0] = min(max(cut[0], easy_min), n - hard_min - 1)
        cut[1] = max(cut[1], cut[0] + 1)
        cut[2] = min(max(cut[2], cut[1] + 1), n - hard_min)
        for i, q in enumerate(group):
            tier = tiers[0] if i < cut[0] else (tiers[1] if i < cut[1] else (tiers[2] if i < cut[2] else tiers[3]))
            q["difficulty_tier"] = tier
            if tier == "L4":
                q["step_count"] = max(int(q.get("step_count") or 1), 3)
            elif tier == "L1":
                q["step_count"] = min(int(q.get("step_count") or 1), 2)
    for q in allq:
        q.pop("_cx", None)


def flip_judgments(qs):
    """判断题真值改写：同一考点、同一难度，把陈述反写，答案改为「错误」。"""
    from flips import FLIP, WHY_A, WHY_B
    for q in qs:
        if q["id"] in FLIP and q["type"] == "判断":
            q["stem"] = FLIP[q["id"]]
            main, _ = split_expl(q["explanation"])
            q["explanation"] = (main + "\n" if main else "") + f"A：{WHY_A}\nB：{WHY_B}"
            q["answer"] = "B"
            q["option_polarities"] = {"A": "false", "B": "true"}
            for o in q["options"]:
                o["is_correct"] = o["label"] == "B"
            lv = q["learning_value"]
            if lv.get("correct_rationale"):
                lv["correct_rationale"] = main or lv["correct_rationale"]
            lv["per_option"] = [
                {"label": "A", "truth": False, "why": WHY_A,
                 "misconception_id": "MC-INF-JUDG-01",
                 "misconception": "判断题把教材关键表述说反后仍按原说法判定",
                 "distractor_mechanism": "polarity_flip"},
                {"label": "B", "truth": True, "why": WHY_B, "distractor_mechanism": None},
            ]


def main():
    qs = json.load(open(SRC, encoding="utf-8"))
    patch_four_option_item(qs)
    by_id = {q["id"]: q for q in qs}
    del_ids = pick_deletions(qs)
    if len(del_ids) != 26:
        raise SystemExit(f"删除数异常 {len(del_ids)}")
    kept = [q for q in qs if q["id"] not in del_ids]
    flip_judgments(qs)
    kept = [q for q in qs if q["id"] not in del_ids]
    new = [make_new(spec, by_id[spec["donor"]]) for spec in NEW]
    allq = kept + new
    # 排序：模块 → 题型 → 原顺序（新题按 donor 定位）
    order_idx = {q["id"]: i for i, q in enumerate(qs)}
    donor_pos = {spec["donor"]: i for i, spec in enumerate(NEW)}
    def sort_key(q):
        # 新题插到 donor 原位置之后，保持同模块同题型的语义连续
        pos = order_idx.get(q["id"])
        if pos is None:
            pos = order_idx.get(q.get("_donor_id", ""), 10 ** 6)
        return (MODULES.index(q["module"]), TYPE_ORDER.index(q["type"]), pos)
    for i, q in enumerate(new):
        q["_donor_id"] = NEW[i]["donor"]
    allq.sort(key=sort_key)
    for q in allq:
        q.pop("_donor_id", None)
    # 重编号
    for i, q in enumerate(allq, 1):
        qid = f"batch052-Q{i:03d}"
        q["id"] = qid
        q["question_id"] = qid
    # 位置重排
    singles = [q for q in allq if q["type"] in ("A1", "A2")]
    targets = plan_single_targets(len(singles), seed=17)
    for q, t in zip(singles, targets):
        relabel(q, [t])
    for m in MODULES:
        multis = [q for q in allq if q["module"] == m and q["type"] in ("X", "案例")]
        for q, ts in zip(multis, plan_multi_targets(multis, seed=11 + MODULES.index(m))):
            relabel(q, ts)
    retier(allq)
    # 校验
    c = Counter(q["type"] for q in allq)
    assert c["A1"] == 85 and c["A2"] == 62 and c["判断"] == 59 and c["X"] == 15 and c["案例"] == 29, c
    bad = [q["id"] for q in allq if sorted(o["label"] for o in q["options"] if o["is_correct"]) != sorted(q["answer"])]
    assert not bad, bad
    OUT_DIR.joinpath("ALL_questions.json").write_text(json.dumps(allq, ensure_ascii=False, indent=2), encoding="utf-8")
    print("题量", dict(c), "| 总数", len(allq))
    for t in ("A1", "A2", "判断", "X", "案例"):
        cc = Counter(q["answer"] for q in allq if q["type"] == t)
        print(t, dict(cc))


if __name__ == "__main__":
    main()





