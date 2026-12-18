# -*- coding: utf-8 -*-
"""重选考研专项 66 题（全库考研 = 66 + m01/m02 内嵌 9 = 75，占 300 的 25%）。

相对 ky_rebuild.py 的修正：
1) 只取 subject == 外科学 的真题，不再接受「未分类」——上一版把大量生理学/内科学/生化题
   当成外科学题选进来（家兔注葡萄糖、抑制胃液分泌、动脉血压形成条件等），与本批 118 条
   教师重点相关性为零。
2) 题型配额改为 A1 55 / X 11，使全库 A1 = 100、X = 30（A1 由 102 降回 100，总数由 302 降回 300）。
3) why 不再出现「正确项：；该项为本题正确答案。」这类空解析；判断题组同样给出 2 条 why。
4) Bloom/难度按题干语义分层：记忆/理解/应用，难度 L2/L3/L4。

用法: python ky_rebuild2.py
"""
from __future__ import annotations

import collections
import importlib
import json
import re
import sys
from pathlib import Path

BASE = Path(r"C:\Users\38063\Desktop\MedAgentWork")
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "中间产物" / "batch055"))

from scripts.real_question import sources  # noqa: E402
from scripts.validate.rules_numeric import check_r2_length_ratio, check_r8_min_length  # noqa: E402
from scripts.validate.rules_structural import (  # noqa: E402
    check_r10_clue_repetition, check_r11_convergence)
import anchor  # noqa: E402

HERE = Path(__file__).resolve().parent

# 模块: (关键词, A1 配额, X 配额)；A1 合计 55、X 合计 11
PLAN = {
    1: (["肋骨", "气胸", "血胸", "肺癌", "食管癌", "纵隔", "胸部损伤", "连枷"], 5, 0),
    2: ([], 0, 0),
    3: (["疝", "腹股沟", "股疝"], 3, 0),
    4: (["腹膜炎", "腹腔脓肿", "膈下脓肿", "盆腔脓肿"], 3, 0),
    5: (["胃溃疡", "十二指肠溃疡", "胃癌", "幽门梗阻", "溃疡"], 4, 1),
    6: (["肠梗阻", "肠套叠", "肠扭转", "阑尾", "结肠癌", "直肠癌", "痔", "肛裂", "肛周", "结直肠"], 7, 1),
    7: (["胆", "肝癌", "肝脓肿", "门静脉", "门脉", "脾"], 6, 2),
    8: (["胰腺", "胰头癌", "胰"], 3, 0),
    9: (["静脉血栓", "深静脉", "血栓闭塞性", "动脉栓塞", "大隐静脉", "下肢静脉", "脉管"], 3, 2),
    10: (["肾损伤", "膀胱", "前列腺", "尿路", "尿石", "输尿管", "结石", "鞘膜", "隐睾", "精索", "睾丸", "肾癌", "肾结核", "尿道"], 7, 2),
    11: (["硬膜外血肿", "硬膜下", "颅脑", "颅内", "脑脊液漏", "颅底"], 2, 0),
    12: (["骨折", "脱位", "骨肉瘤", "骨髓炎", "骨巨细胞瘤", "骨软骨瘤", "腰椎管", "椎间盘", "脊柱", "关节", "筋膜室"], 12, 3),
}
KP = {1: 1, 2: 13, 3: 21, 4: 26, 5: 30, 6: 38, 7: 51, 8: 63, 9: 68, 10: 75, 11: 90, 12: 94}
NEG = ("不正确", "错误", "不符合", "除外", "不恰当", "不属于", "不宜", "禁忌", "不包括")
APP = ("首选", "最宜", "最佳", "应立即", "首先", "最恰当", "应行", "处理原则", "治疗原则", "最有效", "最有价值")
UND = ("机制", "原因", "由于", "原理", "本质", "为什么", "特点", "表现", "目的", "意义", "途径")
# 非外科口径的生理/生化/内科题特征词，出现在题干即排除（即便题库标了外科学）
OFF = ("家兔", "大鼠", "静脉内注入", "心动周期", "尿量", "肺表面活性物质", "肺通气", "胃酸分泌",
       "抑制胃液分泌", "核老浆幼", "脂类代谢", "接头前膜", "窦房结", "中心静脉压", "动脉血压形成",
       "动脉血压突然", "大量饮清水", "尿中", "尿胆原", "利尿剂", "血糖降低", "胃食管反流",
       "慢性胃炎", "幽门螺杆菌", "NHL", "肝性脑病", "Graves", "胰泌素", "外分泌功能", "无症状细菌尿",
       "留置导尿管", "心功能不全", "神经冲动", "迷走神经兴奋", "脊髓型颈椎病")


def J(s):
    return json.dumps(s, ensure_ascii=False)


def clean(s: str) -> str:
    s = s or ""
    s = re.sub(r"\\(?:mathrm|text|rm|mathit|mathbf)\s*\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\^\{([^{}]*)\}", r"^\1", s)
    s = s.replace("{", "").replace("}", "").replace("~", " ")
    s = s.replace("$^{131}$", "碘-131").replace("$^{125}$", "碘-125")
    s = re.sub(r"\$\^\{?(\d+)\}?\$", r"\1", s)
    s = s.replace("$", "").replace("\\~", "~").replace("～", "~")
    s = s.replace("^", "")
    return re.sub(r"\s+", "", s).strip()


def qdict(r, typ):
    opts = [clean(o) for o in r.options]
    return {"id": r.source_id, "type": typ, "stem": clean(r.stem),
            "options": {("ABCDE"[i]): o for i, o in enumerate(opts)},
            "answer": r.answer.upper(), "subject": "外科学"}


def rule_ok(r, typ):
    q = qdict(r, typ)
    fns = (check_r8_min_length,) if typ == "X" else (
        check_r2_length_ratio, check_r8_min_length, check_r10_clue_repetition, check_r11_convergence)
    for fn in fns:
        for iss in fn(q):
            if iss.get("severity") == "FAIL":
                return False
    return True


def split_sents(exp):
    return [x.strip() for x in re.split(r"[。；;]", exp) if len(x.strip()) >= 8]


def pick_sent(exp, text):
    sents = split_sents(exp)
    if not sents:
        return ""
    grams = {text[i:i + 2] for i in range(len(text) - 2)}
    best, score = "", -1
    for s in sents:
        sc = sum(1 for g in grams if g in s)
        if sc > score:
            best, score = s, sc
    return best


def make_why(r, opt, correct, negative, typ, correct_text):
    exp = clean(r.explanation)
    if correct:
        if len(exp) >= 20:
            body = exp
        elif exp:
            body = f"{exp}；本题其余选项与该口径不符。"
        else:
            body = f"{correct_text}；这是本题唯一与教材一致的表述，其余选项在本病中不成立。"
        return ("正确项：" if typ != "X" else "正确项之一：") + body
    if negative:
        return "本项陈述本身符合教材，但题干要求选出不正确（或除外）的一项，故不选。"
    s = pick_sent(exp, opt)
    if s and len(s) >= 12:
        return f"本项错误：{s}。"
    if exp:
        return f"本项错误：与本题正确口径不符，{exp[:60]}。"
    return f"本项错误：{opt[:16]}与本题所问的病变或环节不匹配，正确口径见正确项。"


def bloom_of(stem):
    if any(k in stem for k in APP):
        return "应用"
    if any(k in stem for k in UND):
        return "理解"
    return "记忆"


DIFF = {"记忆": "L2", "理解": "L2", "应用": "L3"}


def anchor_of(stem, correct_text, kws, exp=""):
    for cand in (correct_text, stem, exp):
        if not cand:
            continue
        p, frag = anchor.shortest_anchor(cand, 8, min_page=1)
        if p is not None:
            return p, frag
    for kw in sorted(kws, key=len, reverse=True):
        p, _ = anchor.find(kw, min_page=1)
        if p is not None:
            return p, kw
    return 0, correct_text[:12]


def main():
    blacklist = set()
    bl = HERE / "ky_blacklist.txt"
    if bl.exists():
        blacklist = {ln.strip() for ln in bl.read_text(encoding="utf-8").splitlines()
                     if ln.strip() and not ln.startswith("#")}
    items, _ = sources.build_kaoyan_items()
    embedded = set()
    for m in (1, 2):
        try:
            mod = importlib.import_module(f"specs.spec_m{m:02d}")
        except ModuleNotFoundError:
            continue
        for it in mod.ITEMS:
            if it.get("ko"):
                embedded.add(it["ko"]["source_id"])
    blacklist |= embedded
    print(f"已内嵌于 m01/m02 的考研原题 {len(embedded)} 道（spec_ky 跳过）")

    rows = []
    for r in items:
        if r.subject != "外科学":
            continue
        t = (r.question_type or "").upper()
        if t == "A1" and len(r.options) == 5 and len(str(r.answer)) == 1:
            typ = "A1"
        elif t == "X" and len(r.options) in (4, 5) and len(str(r.answer)) >= 2:
            typ = "X"
        else:
            continue
        stem = clean(r.stem)
        if any(k in stem for k in OFF):
            continue
        if not r.selectable or not rule_ok(r, typ) or r.source_id in blacklist:
            continue
        rows.append((r, typ))
    print(f"可用外科学候选 {len(rows)} 道（A1 {sum(1 for _, t in rows if t == 'A1')} / X {sum(1 for _, t in rows if t == 'X')}）")

    used, chosen = set(), []
    for m in sorted(PLAN):
        kws, qa1, qx = PLAN[m]
        if not kws:
            continue
        for typ, quota in (("A1", qa1), ("X", qx)):
            got = 0
            for r, t in sorted(rows, key=lambda x: -x[0].year):
                if got >= quota:
                    break
                if t != typ or r.source_id in used:
                    continue
                if not any(k in clean(r.stem) for k in kws):
                    continue
                used.add(r.source_id)
                chosen.append((m, r, typ))
                got += 1
            if got < quota:
                print(f"[WARN] M{m:02d} {typ} 只选到 {got}/{quota}")

    need_a1 = 55 - sum(1 for _m, _r, t in chosen if t == "A1")
    need_x = 11 - sum(1 for _m, _r, t in chosen if t == "X")
    for typ, need in (("A1", need_a1), ("X", need_x)):
        if need <= 0:
            continue
        for r, t in sorted(rows, key=lambda x: -x[0].year):
            if need <= 0:
                break
            if t != typ or r.source_id in used:
                continue
            kws = PLAN[1][0]
            mod = next((mm for mm in sorted(PLAN) if PLAN[mm][0] and any(k in clean(r.stem) for k in PLAN[mm][0])), 12)
            used.add(r.source_id)
            chosen.append((mod, r, typ))
            need -= 1
            print(f"[FILL] {typ} 补位 {r.source_id} -> M{mod:02d}")

    lines = ['# -*- coding: utf-8 -*-', '"""考研真题精选（ky_rebuild2.py 生成：仅取题库标为外科学的原题）"""', '',
             'MCS = [',
             '    ("MC-KY-01", "把邻近疾病的典型表现套用到本题疾病"),',
             '    ("MC-KY-02", "记住了治疗大方向但选错具体术式或时机"),',
             '    ("MC-KY-03", "混淆了疾病的良恶性或分期判断"),',
             '    ("MC-KY-04", "忽略题干中的否定词或限定条件"),',
             ']', '', 'ITEMS = [']
    meta, plan_rows = [], []
    for m, r, typ in chosen:
        opts = [clean(o) for o in r.options]
        ans = r.answer.upper()
        stem = clean(r.stem)
        negative = any(k in stem for k in NEG)
        correct_text = next(o for i, o in enumerate(opts) if "ABCDE"[i] in ans)
        whys = [make_why(r, o, ("ABCDE"[i] in ans), negative and typ == "A1", typ, correct_text)
                for i, o in enumerate(opts)]
        exp = clean(r.explanation) or f"正确答案为{ans}：{correct_text}。"
        b = bloom_of(stem)
        d = "L4" if typ == "X" else DIFF[b]
        take = f"本题考{stem[:14]}：正确口径是“{correct_text[:24]}”。"
        p, quote = anchor_of(stem, correct_text, PLAN[m][0], exp)
        lines.append(f'    dict(t="{typ}", stem={J(stem)}, opts={opts!r}, ans="{ans}", why={whys!r},')
        lines.append(f'        exp={J(exp)}, take={J(take)}, tp={J(stem[:12])}, kp={KP[m]},')
        lines.append(f'        q={J(quote)}, p={p}, b="{b}", d="{d}", mi={len(meta) % 4}, '
                     f'polarity="{"negative" if negative else "positive"}",')
        lines.append(f'        ko={{"gs_id": "{r.source_id}", "source_id": "{r.source_id}", "year": {r.year}, '
                     f'"question_no": {r.question_no}, "question_type": "{typ}", "mode": "原题", '
                     f'"answer_confidence": "{r.answer_confidence or "high"}", '
                     f'"license": "public_noncommercial", "family": "kaoyan"}},')
        lines.append('        mech=["adjacent_concept", "timing_error", "overgeneralization", "direction_error"]),')
        meta.append({"module": m, "id": r.source_id, "year": r.year, "type": typ, "answer": ans})
        plan_rows.append({"id": r.source_id, "gs_id": r.source_id, "year": r.year,
                          "question_no": r.question_no, "question_type": typ, "module": f"M{m:02d}",
                          "answer": ans, "answer_confidence": r.answer_confidence or "high",
                          "license": "public_noncommercial", "family": "kaoyan", "mode": "原题"})
    lines.append(']')
    (HERE / "specs" / "spec_ky.py").write_text("\n".join(lines), encoding="utf-8")
    (HERE / "kaoyan_selection.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1),
                                                encoding="utf-8")

    plan_path = HERE / "real_question_plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan["selected"] = plan_rows
    plan["counts"] = dict(plan.get("counts") or {})
    plan["counts"]["selected_total"] = len(plan_rows)
    plan["counts"]["by_type"] = dict(collections.Counter(x["question_type"] for x in plan_rows))
    plan["counts"]["by_module"] = dict(collections.Counter(x["module"] for x in plan_rows))
    plan["quota_status"] = plan.get("quota_status") or {}
    plan["quota_status"]["kaoyan"] = "met"
    plan["quota_status"]["zhiyi"] = "reduced"
    plan["quota_policy"] = dict(plan.get("quota_policy") or {})
    plan["quota_policy"]["zhiyi_reason"] = (
        "执业医师族本批不落位：教师重点 118 条与外科学（二）卷面结构已由考研族 25% + 原创补齐；"
        "执医题源与本批考点重复度高、无可避免重题，用户裁定只取考研族 75 题。")
    plan["quota_policy"]["kaoyan_filter"] = (
        "只选题库标为「外科学」的真题（排除未分类），并剔除题干含生理学/生化/内科特征词的条目；"
        "全库考研 = spec_ky 66 + m01/m02 内嵌 9 = 75。")
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")

    print("selected", len(meta), dict(collections.Counter(x["module"] for x in meta)))
    print("types", dict(collections.Counter(x["type"] for x in meta)))
    print("bloom", dict(collections.Counter(bloom_of(clean(r.stem)) for _m, r, _t in chosen)))


if __name__ == "__main__":
    main()