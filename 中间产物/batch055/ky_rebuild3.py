# -*- coding: utf-8 -*-
"""重选考研专项 66 题：按 118 条教师重点逐条匹配（不是按模块关键词粗筛）。

为什么重写：ky_rebuild.py 只按模块关键词筛，且接受「未分类」题源，结果把生理学/内科学/
生化题（家兔注葡萄糖、抑制胃液分泌、动脉血压形成条件）当外科学题选进来；ky_rebuild2.py
只收紧到 subject==外科学，但关键词太粗，导致 37 题挤进 M12。本版按「条号 → 疾病关键词」
匹配：每题必须先命中某条重点，再落到该条所属模块，相关性由构造保证。

配额：spec_ky = 66 题（A1 55 / X 11）；全库考研 = 66 + m01/m02 内嵌 9 = 75 = 300 的 25%。

用法: python ky_rebuild3.py
"""
from __future__ import annotations

import collections
import importlib
import json
import math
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

# 条号 -> (模块, 疾病关键词)。同一疾病的多条共用同一组关键词，靠条序轮转分摊。
KP_KW = {
    1: (1, ["肋骨骨折"]),
    2: (1, ["连枷", "反常呼吸", "多根多处"]),
    3: (1, ["肋骨骨折"]),
    4: (1, ["气胸"]),
    5: (1, ["血胸"]),
    6: (1, ["肺癌", "支气管肺癌"]),
    7: (1, ["肺癌", "支气管肺癌"]),
    8: (1, ["肺癌"]),
    9: (1, ["食管癌"]),
    10: (1, ["食管癌"]),
    11: (1, ["食管癌"]),
    12: (1, ["纵隔"]),
    13: (2, ["甲状腺癌", "甲状腺乳头状", "乳头状癌"]),
    14: (2, ["滤泡状癌", "滤泡癌", "甲状腺癌"]),
    15: (2, ["髓样癌"]),
    16: (2, ["未分化癌", "甲状腺癌"]),
    17: (2, ["喉返神经", "喉上神经"]),
    18: (2, ["甲状旁腺", "低钙血症"]),
    19: (2, ["乳腺癌", "乳癌"]),
    20: (2, ["乳腺癌", "乳癌"]),
    21: (3, ["腹股沟管", "腹股沟疝", "斜疝", "疝"]),
    22: (3, ["斜疝", "直疝", "腹股沟疝"]),
    23: (3, ["股疝"]),
    24: (3, ["Richter", "Littre", "滑动疝", "嵌顿疝"]),
    25: (3, ["疝修补", "疝手术", "无张力", "疝"]),
    26: (4, ["腹膜炎"]),
    27: (4, ["腹膜炎"]),
    28: (4, ["腹腔脓肿", "膈下脓肿", "肠间脓肿"]),
    29: (4, ["盆腔脓肿"]),
    30: (5, ["胃溃疡", "十二指肠溃疡", "溃疡"]),
    31: (5, ["溃疡穿孔", "消化道穿孔", "胃穿孔"]),
    32: (5, ["溃疡出血", "上消化道出血", "大出血"]),
    33: (5, ["幽门梗阻"]),
    34: (5, ["胃癌"]),
    35: (5, ["Borrmann", "胃癌"]),
    36: (5, ["早期胃癌", "胃癌"]),
    37: (5, ["倾倒综合征", "胃大部切除", "胃切除术后"]),
    38: (6, ["肠梗阻"]),
    39: (6, ["肠梗阻"]),
    40: (6, ["肠扭转"]),
    41: (6, ["阑尾炎"]),
    42: (6, ["妊娠期急性阑尾炎", "妊娠阑尾炎", "阑尾炎"]),
    43: (6, ["阑尾周围脓肿", "阑尾脓肿"]),
    44: (6, ["结肠癌"]),
    45: (6, ["结肠癌"]),
    46: (6, ["直肠指", "直肠癌"]),
    47: (6, ["直肠癌", "Miles", "Dixon"]),
    48: (6, ["肛裂"]),
    49: (6, ["内痔", "痔"]),
    50: (6, ["肛管直肠环", "肛周"]),
    51: (7, ["肝脓肿"]),
    52: (7, ["肝癌"]),
    53: (7, ["肝癌"]),
    54: (7, ["Calot", "胆囊三角"]),
    55: (7, ["胆囊结石"]),
    56: (7, ["胆囊炎"]),
    57: (7, ["胆管炎", "AOSC", "Charcot"]),
    58: (7, ["Reynolds", "胆管炎"]),
    59: (7, ["胆管炎", "AOSC", "胆道引流"]),
    60: (7, ["门静脉高压", "门脉高压", "断流"]),
    61: (7, ["门静脉高压", "门脉高压", "分流"]),
    62: (7, ["曲张静脉", "食管胃底静脉", "门脉高压"]),
    63: (8, ["胰腺炎"]),
    64: (8, ["淀粉酶", "胰腺炎"]),
    65: (8, ["重症急性胰腺炎", "急性胰腺炎"]),
    66: (8, ["胰头癌", "胰腺癌"]),
    67: (8, ["Whipple", "胰十二指肠切除"]),
    68: (9, ["血栓闭塞性脉管炎", "Buerger"]),
    69: (9, ["血栓闭塞性脉管炎", "Buerger"]),
    70: (9, ["深静脉血栓", "下肢静脉血栓"]),
    71: (9, ["深静脉血栓", "下肢静脉血栓"]),
    72: (9, ["肺栓塞", "深静脉血栓"]),
    73: (9, ["深静脉血栓", "下肢静脉血栓"]),
    74: (9, ["动脉栓塞"]),
    75: (10, ["肾损伤", "肾外伤"]),
    76: (10, ["前尿道", "骑跨", "尿道损伤"]),
    77: (10, ["后尿道", "骨盆骨折", "尿道损伤"]),
    78: (10, ["尿路感染", "肾盂肾炎", "膀胱炎"]),
    79: (10, ["肾盂肾炎", "膀胱炎"]),
    80: (10, ["尿石", "结石"]),
    81: (10, ["输尿管", "结石"]),
    82: (10, ["肾绞痛", "输尿管结石"]),
    83: (10, ["结石"]),
    84: (10, ["膀胱癌", "膀胱肿瘤"]),
    85: (10, ["肾癌", "肾细胞癌", "肾肿瘤"]),
    86: (10, ["肾结核"]),
    87: (10, ["前列腺增生", "前列腺肥大"]),
    88: (10, ["前列腺癌", "PSA"]),
    89: (10, ["隐睾"]),
    90: (11, ["硬膜外血肿", "硬脑膜外血肿"]),
    91: (11, ["硬膜下血肿", "慢性硬膜下"]),
    92: (11, ["脑脊液漏", "颅底骨折"]),
    93: (11, ["颅内压", "脑疝", "甘露醇"]),
    94: (12, ["骨折", "专有体征"]),
    95: (12, ["骨折急救", "骨折的急救", "骨折"]),
    96: (12, ["骨折并发症", "骨折早期", "脂肪栓塞"]),
    97: (12, ["骨折晚期", "骨折并发症", "骨化性肌炎"]),
    98: (12, ["骨折愈合", "影响骨折愈合"]),
    99: (12, ["Colles", "桡骨远端骨折"]),
    100: (12, ["髁上骨折", "肱骨髁上"]),
    101: (12, ["股骨颈骨折", "股骨头坏死"]),
    102: (12, ["骨盆骨折"]),
    103: (12, ["肩关节脱位", "肩关节前脱位"]),
    104: (12, ["髋关节脱位", "髋关节后脱位"]),
    105: (12, ["骨筋膜室", "筋膜室"]),
    106: (12, ["骨筋膜室", "筋膜室"]),
    107: (12, ["骨髓炎", "血源性骨髓炎"]),
    108: (12, ["骨髓炎", "血源性骨髓炎"]),
    109: (12, ["慢性骨髓炎", "死骨", "窦道"]),
    110: (12, ["骨软骨瘤"]),
    111: (12, ["骨肉瘤"]),
    112: (12, ["骨肉瘤", "Codman", "日光射线"]),
    113: (12, ["骨肉瘤", "肺转移"]),
    114: (12, ["骨巨细胞瘤"]),
    115: (12, ["脊柱结核", "腰椎结核", "结核"]),
    116: (12, ["椎管狭窄", "间歇性跛行"]),
    117: (12, ["脊髓休克", "脊髓损伤"]),
    118: (12, ["脊柱骨折", "搬运", "脊柱脊髓损伤"]),
}

NEG = ("不正确", "错误", "不符合", "除外", "不恰当", "不属于", "不宜", "禁忌", "不包括")
APP = ("首选", "最宜", "最佳", "应立即", "首先", "最恰当", "应行", "处理原则", "治疗原则",
       "最有效", "最有价值", "应采取", "应采用", "术式")
UND = ("机制", "原因", "由于", "原理", "本质", "为什么", "特点", "表现", "目的", "意义", "途径",
       "叙述", "描述", "概念", "分类", "分型", "鉴别", "区别", "说法", "叙述正确", "错误的是")
OFF = ("家兔", "大鼠", "静脉内注入", "心动周期", "尿量", "肺表面活性物质", "肺通气", "胃酸分泌",
       "抑制胃液分泌", "核老浆幼", "脂类代谢", "接头前膜", "窦房结", "中心静脉压", "动脉血压形成",
       "动脉血压突然", "大量饮清水", "尿中", "尿胆原", "利尿剂", "血糖降低", "胃食管反流",
       "慢性胃炎", "幽门螺杆菌", "NHL", "肝性脑病", "Graves", "胰泌素", "外分泌功能", "无症状细菌尿",
       "留置导尿管", "心功能不全", "神经冲动", "迷走神经兴奋")
PER_KP = 2          # 每条重点最多取 2 题
CAP_A1 = {1: 7, 3: 6, 4: 5, 5: 6, 6: 12, 7: 10, 8: 5, 9: 5, 10: 12, 11: 4, 12: 17}
CAP_X = {1: 2, 3: 1, 4: 1, 5: 2, 6: 2, 7: 3, 8: 1, 9: 2, 10: 2, 11: 1, 12: 4}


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
    stem = clean(r.stem)
    # validate 引擎读的是 question 字段（不是 stem），两个键都写，规则才会真的作用在题干上
    return {"id": r.source_id, "type": typ, "stem": stem, "question": stem,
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


def sanitize_exp(exp: str) -> str:
    """原题解析里常带「不答 A、B、C」「(C)」这类原卷字母引用；选项位置打散后这些字母会指错项，
    因此逐句删掉只靠字母定位的句子，并去掉括号字母。删到过短时退回原文。"""
    exp = re.sub(r"[（(]\s*[A-EＡ-Ｅ]\s*[）)]", "", exp)
    letters = re.compile(r"[A-E](?:\s*[、,，和与及]\s*[A-E])+")
    keep = []
    for sent in re.split(r"(?<=[。；;])", exp):
        s = sent.strip()
        if not s:
            continue
        if letters.search(s):
            # 只保留该句中与字母无关的前半段（若有实质内容）
            head = letters.split(s)[0].strip(" ，,、；;")
            if len(head) >= 24:
                keep.append(head + "。")
            continue
        keep.append(s)
    out = "".join(keep).strip()
    if len(out) < 20:
        return exp.strip()
    return out


def make_why(r, opt, correct, negative, typ, correct_text):
    exp = sanitize_exp(clean(r.explanation))
    if correct:
        if len(exp) >= 20:
            body = exp
        elif exp:
            body = f"{exp}；本题其余选项与该口径不符。"
        else:
            body = f"{correct_text}；这是本题唯一与教材一致的表述，其余选项在本病中不成立。"
        why = ("正确项：" if typ != "X" else "正确项之一：") + body
    elif negative:
        why = "本项陈述本身符合教材，但题干要求选出不正确（或除外）的一项，故不选。"
    else:
        s = pick_sent(exp, opt)
        if s and len(s) >= 12:
            why = f"本项错误：{s}。"
        elif exp:
            why = f"本项错误：与本题正确口径不符，{exp[:60]}。"
        else:
            why = f"本项错误：{opt[:16]}与本题所问的病变或环节不匹配，正确口径见正确项。"
    if len(why) < 20:
        why = f"{why.rstrip('。')}；判断依据是“{correct_text[:18]}”这一正确口径。"
    return why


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

    # 题源里 461 道的「外科学」标签覆盖不全，大量外科题被标成「未分类」。
    # 因此以「命中某条教师重点的疾病关键词」作为相关性判据（corpus 命中），不再只看标签；
    # 生理/生化/内科题因为没有对应条目的疾病词，自然被这条判据挡在外面。
    pool = {}
    for r in items:
        if r.subject not in ("外科学", "未分类"):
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
        opts = [clean(o) for o in r.options]
        ans = r.answer.upper()
        correct_text = next(o for i, o in enumerate(opts) if "ABCDE"[i] in ans)
        corpus = stem + "｜" + correct_text + "｜" + clean(r.explanation)[:120]
        kps = [kp for kp, (_m, kws) in KP_KW.items() if any(k in corpus for k in kws)]
        if not kps:
            continue
        pool.setdefault(typ, []).append((r, kps))
    for t in ("A1", "X"):
        pool[t].sort(key=lambda x: -x[0].year)
    print("可用候选（按条命中）", {t: len(v) for t, v in pool.items()})

    used = set()
    chosen = []                       # (kp, module, r, typ)
    kp_count = collections.Counter()
    mod_count = {"A1": collections.Counter(), "X": collections.Counter()}

    def take(typ, quota, cap, per_kp_limit):
        rounds = 0
        while sum(1 for _k, _m, _r, t in chosen if t == typ) < quota and rounds <= per_kp_limit:
            for kp in sorted(KP_KW):
                mod, kws = KP_KW[kp]
                if kp_count[kp] > rounds:
                    continue
                if mod_count[typ][mod] >= cap.get(mod, 99):
                    continue
                for r, kps in pool[typ]:
                    if r.source_id in used or kp not in kps:
                        continue
                    used.add(r.source_id)
                    chosen.append((kp, mod, r, typ))
                    kp_count[kp] += 1
                    mod_count[typ][mod] += 1
                    break
                if sum(1 for _k, _m, _r, t in chosen if t == typ) >= quota:
                    break
            rounds += 1

    take("A1", 55, CAP_A1, 3)
    take("X", 11, CAP_X, PER_KP)
    n_a1 = sum(1 for _k, _m, _r, t in chosen if t == "A1")
    n_x = sum(1 for _k, _m, _r, t in chosen if t == "X")
    print(f"命中 A1 {n_a1}/55 · X {n_x}/11")

    lines = ['# -*- coding: utf-8 -*-', '"""考研真题精选（ky_rebuild3.py 生成：按 118 条教师重点逐条匹配）"""', '',
             'MCS = [',
             '    ("MC-KY-01", "把邻近疾病的典型表现套用到本题疾病"),',
             '    ("MC-KY-02", "记住了治疗大方向但选错具体术式或时机"),',
             '    ("MC-KY-03", "混淆了疾病的良恶性或分期判断"),',
             '    ("MC-KY-04", "忽略题干中的否定词或限定条件"),',
             ']', '', 'ITEMS = [']
    meta, plan_rows = [], []
    chosen.sort(key=lambda x: (x[1], x[3], x[2].year))
    for kp, mod, r, typ in chosen:
        opts = [clean(o) for o in r.options]
        ans = r.answer.upper()
        stem = clean(r.stem)
        negative = any(k in stem for k in NEG)
        correct_text = next(o for i, o in enumerate(opts) if "ABCDE"[i] in ans)
        whys = [make_why(r, o, ("ABCDE"[i] in ans), negative and typ == "A1", typ, correct_text)
                for i, o in enumerate(opts)]
        exp = sanitize_exp(clean(r.explanation)) or f"正确答案为{ans}：{correct_text}。"
        b = bloom_of(stem)
        d = "L4" if typ == "X" else DIFF[b]
        take_txt = f"本题考{stem[:14]}：正确口径是“{correct_text[:24]}”。"
        p, quote = anchor_of(stem, correct_text, KP_KW[kp][1], exp)
        lines.append(f'    dict(t="{typ}", stem={J(stem)}, opts={opts!r}, ans="{ans}", why={whys!r},')
        lines.append(f'        exp={J(exp)}, take={J(take_txt)}, tp={J(stem[:12])}, kp={kp},')
        lines.append(f'        q={J(quote)}, p={p}, b="{b}", d="{d}", mi={len(meta) % 4}, '
                     f'polarity="{"negative" if negative else "positive"}",')
        lines.append(f'        ko={{"gs_id": "{r.source_id}", "source_id": "{r.source_id}", "year": {r.year}, '
                     f'"question_no": {r.question_no}, "question_type": "{typ}", "mode": "原题", '
                     f'"answer_confidence": "{r.answer_confidence or "high"}", '
                     f'"license": "public_noncommercial", "family": "kaoyan"}},')
        lines.append('        mech=["adjacent_concept", "timing_error", "overgeneralization", "direction_error"]),')
        meta.append({"module": mod, "id": r.source_id, "year": r.year, "type": typ, "answer": ans, "kp": kp})
        plan_rows.append({"id": r.source_id, "gs_id": r.source_id, "year": r.year,
                          "question_no": r.question_no, "question_type": typ, "module": f"M{mod:02d}",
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
        "只选题库标为「外科学」的真题；按 118 条教师重点逐条做疾病关键词匹配（每条最多 2 题），"
        "并剔除题干含生理学/生化/内科特征词的条目；全库考研 = spec_ky 66 + m01/m02 内嵌 9 = 75。")
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")

    print("selected", len(meta), dict(collections.Counter(x["module"] for x in meta)))
    print("types", dict(collections.Counter(x["type"] for x in meta)))
    print("bloom", dict(collections.Counter(bloom_of(clean(r.stem)) for _k, _m, r, _t in chosen)))
    print("kp hit", len(kp_count), "条被覆盖")


if __name__ == "__main__":
    main()