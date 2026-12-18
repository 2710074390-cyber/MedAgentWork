# -*- coding: utf-8 -*-
import sys, collections, re
from pathlib import Path
BASE = Path(r"C:\Users\38063\Desktop\MedAgentWork")
sys.path.insert(0, str(BASE))
from scripts.real_question import sources
from scripts.validate.rules_numeric import check_r2_length_ratio, check_r8_min_length
from scripts.validate.rules_structural import (check_r10_clue_repetition, check_r11_convergence)

PLAN = {
    1: ["胸", "肺", "食管", "纵隔", "肋骨"], 2: ["甲状腺", "乳腺", "乳癌", "甲亢"],
    3: ["疝", "腹股沟", "股疝"], 4: ["腹膜炎", "腹腔脓肿", "膈下脓肿"],
    5: ["溃疡", "胃癌", "胃", "十二指肠", "幽门", "上消化道"],
    6: ["肠梗阻", "肠套叠", "阑尾", "结肠癌", "直肠癌", "痔", "肛裂", "肛周"],
    7: ["肝", "胆", "脾", "门静脉"], 8: ["胰腺"],
    9: ["静脉", "动脉", "血栓", "脉管", "雷诺", "大隐静脉"],
    10: ["肾", "膀胱", "前列腺", "尿", "结石", "精索", "鞘膜", "隐睾", "阴茎", "睾丸"],
    11: ["颅", "脑", "脊髓", "神经", "垂体", "胶质", "动脉瘤"],
    12: ["骨折", "脱位", "骨", "关节", "腰", "颈", "半月板", "腱"],
}


def clean(s):
    s = s or ""
    s = s.replace("$^{131}$", "碘-131").replace("$^{125}$", "碘-125")
    s = re.sub(r"\$\^\{?(\d+)\}?\$", r"\1", s)
    s = s.replace("$", "").replace("\\~", "~").replace("～", "~")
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
print("raw A1", sum(1 for r, t in rows if t == "A1"), "X", sum(1 for r, t in rows if t == "X"))
ok = {}
for r, t in rows:
    ok[(r.source_id, t)] = rule_ok(r, t)
print("rulepass A1", sum(1 for (sid, t), v in ok.items() if t == "A1" and v),
      "X", sum(1 for (sid, t), v in ok.items() if t == "X" and v))
for m, kws in PLAN.items():
    c = collections.Counter()
    for r, t in rows:
        if not ok[(r.source_id, t)]:
            continue
        if any(k in clean(r.stem) for k in kws):
            c[t] += 1
    print(f"M{m:02d}", dict(c))