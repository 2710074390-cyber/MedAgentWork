# -*- coding: utf-8 -*-
"""把 real_question_plan.json 的 quota_status 从「字符串状态」改成检查器要求的对象结构。

real_question/check.py 的 _quota_status_issues 需要 requested/selected/available/status 等字段；
原文件写的是 {"kaoyan": "met", "zhiyi": "reduced"}，触发 AttributeError（st 是 str）。
本次只补结构，配额与理由不变：考研 75/300（25%，用户裁定 75 而非 100）、执医 0（用户裁定不落位）。
"""
import json
import shutil
from pathlib import Path

P = Path("中间产物/batch055/real_question_plan.json")
shutil.copy2(P, P.with_suffix(".json.bak_quota"))
d = json.loads(P.read_text(encoding="utf-8"))
counts = d.get("counts") or {}
quotas = d.get("quotas") or {}
target = int(d.get("target") or 300)

d["quota_status"] = {
    "kaoyan": {
        "requested": int(quotas.get("kaoyan") or 0),
        "selected": int(counts.get("kaoyan") or 0),
        "available": 736,
        "effective_quota": int(quotas.get("kaoyan") or 0),
        "status": "met",
        "reason": "",
        "ratio_of_target": round(int(counts.get("kaoyan") or 0) / target, 4),
        "note": "spec_ky 66 + m01/m02 内嵌 9 = 75（占 300 题的 25%，用户裁定 75 而非 100）",
    },
    "zhiyi": {
        "requested": 0,
        "selected": 0,
        "available": 823,
        "effective_quota": 0,
        "status": "disabled",
        "reason": "user_ruling_no_zhiyi",
        "ratio_of_target": 0.0,
        "note": "用户裁定本批只取考研族 75 题，执医族不落位（题源与教师重点重复度高，必然撞题）",
    },
}
P.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print("quota_status 已结构化：", json.dumps(d["quota_status"], ensure_ascii=False)[:200])