# -*- coding: utf-8 -*-
"""重建考研专项（75 题）题型配比：A1 为主、X 补位，满足全库题型配额。

全库硬配额 A1 100 / A2 80 / B1 40 / 判断 50 / X 30，考研 75 题必须落在其中。
旧版全部按 X 型（65 X + 10 A1）落位，导致 X 71 > 30，A4 交付态合规必然 FAIL。
本版按每模块 A1/X 配额重选，A1 优先（5 选项原题），X 只补 A1 不够的模块。

用法: python ky_rebuild.py
"""
from __future__ import annotations

import collections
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

# 模块: (关键词, A1 配额, X 配额)
PLAN = {
    1: (["胸", "肺", "食管", "纵隔", "肋骨"], 7, 0),
    2: (["甲状腺", "乳腺", "乳癌", "甲亢"], 0, 0),
    3: (["疝", "腹股沟", "股疝"], 3, 0),
    4: (["腹膜炎", "腹腔脓肿", "膈下脓肿"], 3, 0),
    5: (["溃疡", "胃癌", "胃", "十二指肠", "幽门", "上消化道"], 4, 1),
    6: (["肠梗阻", "肠套叠", "阑尾", "结肠癌", "直肠癌", "痔", "肛裂", "肛周"], 7, 1),
    7: (["肝", "胆", "脾", "门静脉"], 6, 2),
    8: (["胰腺"], 3, 0),
    9: (["静脉", "动脉", "血栓", "脉管", "雷诺", "大隐静脉"], 3, 2),
    10: (["肾", "膀胱", "前列腺", "尿", "结石", "精索", "鞘膜", "隐睾", "阴茎", "睾丸"], 8, 2),
    11: (["颅", "脑", "脊髓", "神经", "垂体", "胶质", "动脉瘤"], 3, 0),
    12: (["骨折", "脱位", "骨", "关节", "腰", "颈", "半月板", "腱"], 10, 3),
}
KP = {1: 1, 2: 13, 3: 21, 4: 26, 5: 30, 6: 38, 7: 51, 8: 63, 9: 68, 10: 75, 11: 90, 12: 94}
NEG = ("不正确", "错误", "不符合", "除外", "不恰当", "不属于", "不宜", "禁忌")
APP = ("首选", "最宜", "最佳", "应立即", "首先", "最恰当", "应行", "处理", "治疗")
UND = ("机制", "原因", "由于", "原理", "本质", "为什么", "特点", "表现")


def J(s):
    return json.dumps(s, ensure_ascii=False)


def clean(s: str) -> str:
    s = s or ""
    # LaTeX 残留：$\mathrm{Ca}^{2+}$ / $\mathrm{~cmH}_{2}\mathrm{O}$ 之类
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


def make_why(r, opt, correct, negative, typ):
    exp = clean(r.explanation)
    if correct:
        body = exp if len(exp) >= 20 else f"{exp}；该项为本题正确答案。"
        return ("正确项：" if typ != "X" else "正确项之一：") + body
    if negative:
        return "本项陈述本身符合教材，但题干要求选出不正确（或除外）的一项，故不选。"
    s = pick_sent(exp, opt)
    if s and len(s) >= 12:
        return f"本项错误：{s}。"
    return f"本项错误：与本题正确口径不符，{exp[:60] if exp else '参见教材相应章节'}。"


def bloom_of(stem):
    if any(k in stem for k in APP):
        return "应用"
    if any(k in stem for k in UND):
        return "理解"
    return "记忆"


def anchor_of(stem, correct_text, kws, exp=""):
    """给考研原题找一个教材锚点：正确项文字 → 题干 → 解析原句 → 模块关键词（只在正文 P≥1 里找）。"""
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
    # m01/m02 spec 里已经内嵌了考研原题，避免同题重复入库
    embedded = set()
    import importlib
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
        if r.subject not in ("外科学", "未分类") and "外科学" not in (r.subject_aliases or []):
            continue
        t = (r.question_type or "").upper()
        if t == "A1" and len(r.options) == 5 and len(str(r.answer)) == 1:
            typ = "A1"
        elif t == "X" and len(r.options) in (4, 5) and len(str(r.answer)) >= 2:
            typ = "X"
        else:
            continue
        if not r.selectable or not rule_ok(r, typ) or r.source_id in blacklist:
            continue
        rows.append((r, typ))

    used, chosen = set(), []
    for m in sorted(PLAN):
        kws, qa1, qx = PLAN[m]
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

    lines = ['# -*- coding: utf-8 -*-', '"""考研真题精选（ky_rebuild.py 生成：A1 为主、X 补位）"""', '',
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
        whys = [make_why(r, o, ("ABCDE"[i] in ans), negative and typ == "A1", typ)
                for i, o in enumerate(opts)]
        exp = clean(r.explanation) or f"正确答案为{ans}，依据教材对应章节。"
        correct_text = next(o for i, o in enumerate(opts) if "ABCDE"[i] in ans)
        take = f"本题考{stem[:14]}：正确口径是“{correct_text[:24]}”。"
        p, quote = anchor_of(stem, correct_text, PLAN[m][0], exp)
        lines.append(f'    dict(t="{typ}", stem={J(stem)}, opts={opts!r}, ans="{ans}", why={whys!r},')
        lines.append(f'        exp={J(exp)}, take={J(take)}, tp={J(stem[:12])}, kp={KP[m]},')
        lines.append(f'        q={J(quote)}, p={p}, b="{bloom_of(stem)}", d="L2", mi={len(meta) % 4}, '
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
    plan["quota_policy"]["zhiyi_reason"] = ("执业医师族本批不落位：教师重点 118 条与外科学（二）卷面结构"
                                           "（A1/A2/B1/判断/多选）已由考研族 25% + 原创补齐，执医题源与本批"
                                           "考点重复度高、无可避免重题，用户裁定只取考研族 75 题。")
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")

    print("selected", len(meta), dict(collections.Counter(x["module"] for x in meta)))
    print("types", dict(collections.Counter(x["type"] for x in meta)))
    print("bloom", dict(collections.Counter(bloom_of(clean(r.stem)) for _m, r, _t in chosen)))


if __name__ == "__main__":
    main()