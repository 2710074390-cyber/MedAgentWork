# -*- coding: utf-8 -*-
"""给 M03–M12 分配 Bloom / 难度配额（比例法 + 最大余数），输出任务书表格。"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEW_TYPE = {
    "M03": dict(A1=1, A2=4, B1=2, 判断=2, X=1),
    "M04": dict(A1=1, A2=3, B1=0, 判断=2, X=1),
    "M05": dict(A1=2, A2=5, B1=4, 判断=3, X=1),
    "M06": dict(A1=4, A2=9, B1=4, 判断=6, X=2),
    "M07": dict(A1=4, A2=8, B1=4, 判断=5, X=2),
    "M08": dict(A1=2, A2=4, B1=2, 判断=1, X=1),
    "M09": dict(A1=2, A2=5, B1=2, 判断=3, X=1),
    "M10": dict(A1=4, A2=11, B1=6, 判断=6, X=1),
    "M11": dict(A1=1, A2=3, B1=0, 判断=2, X=1),
    "M12": dict(A1=9, A2=18, B1=12, 判断=12, X=2),
}
BLOOM_W = {"记忆": 0.08, "理解": 0.15, "应用": 0.53, "分析": 0.24}
DIFF_W = {"L1": 0.10, "L2": 0.28, "L3": 0.40, "L4": 0.22}


def split(n, weights):
    raw = {k: w * n for k, w in weights.items()}
    base = {k: int(v) for k, v in raw.items()}
    rest = n - sum(base.values())
    for k in sorted(raw, key=lambda k: -(raw[k] - base[k]))[:rest]:
        base[k] += 1
    return base


rows = []
for m in sorted(NEW_TYPE):
    n = sum(NEW_TYPE[m].values())
    b = split(n, BLOOM_W)
    d = split(n, DIFF_W)
    rows.append((m, n, NEW_TYPE[m], b, d))
    print(f"{m}\tn={n}\ttype={NEW_TYPE[m]}\tbloom={b}\tdiff={d}")

tot_b, tot_d = {}, {}
for _m, _n, _t, b, d in rows:
    for k, v in b.items():
        tot_b[k] = tot_b.get(k, 0) + v
    for k, v in d.items():
        tot_d[k] = tot_d.get(k, 0) + v
print("合计 bloom", tot_b, "diff", tot_d)

Path(HERE / "_quota_table.json").write_text(json.dumps(
    [{"module": m, "n": n, "type": t, "bloom": b, "diff": d} for m, n, t, b, d in rows],
    ensure_ascii=False, indent=1), encoding="utf-8")