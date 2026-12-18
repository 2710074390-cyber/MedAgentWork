# -*- coding: utf-8 -*-
"""从考研真题库自动挑选 75 道与教师重点相关的题，生成 specs/spec_ky.py。

筛选：外科学、A1(5选项)/X、答案可信、R2/R8/R10/R11/R13（X 只查 R8）。
解析：优先用题库 explanation 生成逐项 why；无可引用句时用保守表述。
"""
import json, re, sys
from pathlib import Path

BASE = Path(r"C:\Users\38063\Desktop\MedAgentWork")
sys.path.insert(0, str(BASE))
from scripts.real_question import sources
from scripts.validate.rules_numeric import check_r2_length_ratio, check_r8_min_length
from scripts.validate.rules_structural import (check_r10_clue_repetition,
                                               check_r11_convergence,
                                               check_r13_length_ceiling)

HERE = Path(__file__).resolve().parent

PLAN = {
    1: (["胸", "肺", "食管", "纵隔", "肋骨"], 7),
    2: (["甲状腺", "乳腺", "乳癌", "甲亢"], 5),
    3: (["疝", "腹股沟", "股疝"], 3),
    4: (["腹膜炎", "腹腔脓肿", "膈下脓肿"], 3),
    5: (["溃疡", "胃癌", "胃", "十二指肠", "幽门", "上消化道"], 5),
    6: (["肠梗阻", "肠套叠", "阑尾", "结肠癌", "直肠癌", "痔", "肛裂", "肛周"], 8),
    7: (["肝", "胆", "脾", "门静脉"], 8),
    8: (["胰腺"], 3),
    9: (["静脉", "动脉", "血栓", "脉管", "雷诺", "大隐静脉"], 5),
    10: (["肾", "膀胱", "前列腺", "尿", "结石", "精索", "鞘膜", "隐睾", "阴茎", "睾丸"], 10),
    11: (["颅", "脑", "脊髓", "神经", "垂体", "胶质", "动脉瘤"], 3),
    12: (["骨折", "脱位", "骨", "关节", "腰", "颈", "半月板", "腱"], 15),
}
KP = {1: 1, 2: 13, 3: 21, 4: 26, 5: 30, 6: 38, 7: 51, 8: 63, 9: 68, 10: 75, 11: 90, 12: 94}
NEG = ("不正确", "错误", "不符合", "除外", "不恰当", "不属于", "不宜", "禁忌")


def J(s):
    return json.dumps(s, ensure_ascii=False)


def clean(s: str) -> str:
    s = s or ""
    s = s.replace("$^{131}$", "碘-131").replace("$^{125}$", "碘-125")
    s = re.sub(r"\$\^\{?(\d+)\}?\$", r"\1", s)
    s = s.replace("$", "").replace("\\~", "~").replace("～", "~")
    s = re.sub(r"\s+", "", s)
    return s.strip()


def qdict(r, typ):
    opts = [clean(o) for o in r.options]
    return {"id": r.source_id, "type": typ, "stem": clean(r.stem),
            "options": {("ABCDE"[i]): o for i, o in enumerate(opts)},
            "answer": r.answer.upper(), "subject": "外科学"}


def rule_ok(r, typ):
    q = qdict(r, typ)
    fns = (check_r8_min_length,) if typ == "X" else (
        check_r2_length_ratio, check_r8_min_length,
        check_r10_clue_repetition, check_r11_convergence)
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
    grams = {text[i:i + 2] for i in range(len(text) - 1)}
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


def main():
    items, _ = sources.build_kaoyan_items()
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
        if not r.selectable:
            continue
        rows.append((r, typ))

    used, chosen = set(), []
    for m in sorted(PLAN):
        kws, quota = PLAN[m]
        got = 0
        for r, typ in sorted(rows, key=lambda x: -x[0].year):
            if got >= quota:
                break
            if r.source_id in used or not any(k in clean(r.stem) for k in kws):
                continue
            if not rule_ok(r, typ):
                continue
            used.add(r.source_id)
            chosen.append((m, r, typ))
            got += 1
        if got < quota:
            print(f"[WARN] M{m:02d} 只选到 {got}/{quota}")

    lines = ['# -*- coding: utf-8 -*-', '"""考研真题精选（自动生成后人工复核）"""', '',
             'MCS = [',
             '    ("MC-KY-01", "把邻近疾病的典型表现套用到本题疾病"),',
             '    ("MC-KY-02", "记住了治疗大方向但选错具体术式或时机"),',
             '    ("MC-KY-03", "混淆了疾病的良恶性或分期判断"),',
             '    ("MC-KY-04", "忽略题干中的否定词或限定条件"),',
             ']', '', 'ITEMS = [']
    meta = []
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
        quote = correct_text if len(correct_text) >= 5 else stem[:16]
        lines.append(f'    dict(t="{typ}", stem={J(stem)}, opts={opts!r}, ans="{ans}", why={whys!r},')
        lines.append(f'        exp={J(exp)}, take={J(take)}, tp={J(stem[:12])}, kp={KP[m]},')
        lines.append(f'        q={J(quote)}, p=0, b="记忆", d="L2", mi={len(meta) % 4}, '
                     f'polarity="{"negative" if negative else "positive"}",')
        lines.append(f'        ko={{"gs_id": "{r.source_id}", "source_id": "{r.source_id}", "year": {r.year}, '
                     f'"question_no": {r.question_no}, "question_type": "{typ}", "mode": "原题", '
                     f'"answer_confidence": "{r.answer_confidence or "high"}", '
                     f'"license": "public_noncommercial", "family": "kaoyan"}},')
        lines.append('        mech=["adjacent_concept", "timing_error", "overgeneralization", "direction_error"]),')
        meta.append({"module": m, "id": r.source_id, "year": r.year, "type": typ, "answer": ans})
    lines.append(']')
    (HERE / "specs" / "spec_ky.py").write_text("\n".join(lines), encoding="utf-8")
    (HERE / "kaoyan_selection.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    print("selected", len(meta), dict(Counter(x["module"] for x in meta)))


if __name__ == "__main__":
    main()

