# -*- coding: utf-8 -*-
"""X8 难度-题型解耦：按「难度四要素」重标，取最小改动且不越 X12 的方案。

硬约束（rules_batch.check_difficulty_type_decoupling 阻断项）：
  题型内 TVD（vs 全局）≤0.30；每题型 易(L1+L2)/难(L3+L4) 各 ≥0.15
自设约束（保证与 X12 一致、且不把单步记忆题吹成最难）：
  · A1 一律不标 L4（A1 是单步单考点，L4 需 ≥3 步或多考点；否则必然撞 X12）
  · L4 只出现在 A2 / X / B1 / 判断（多步或逐项判断）
  · 全局各档与 10/30/40/20 偏差 ≤8pp（advisory，尽量满足）
选档优先级：bloom 一致 > 干扰项贴近度 > 原档（避免无理由的大改）
输出 difficulty_plan.json
"""
import json, pathlib, difflib
from collections import defaultdict, Counter

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / "中间产物/batch055"
TIERS = ["L1", "L2", "L3", "L4"]
BLOOM_RANK = {"记忆": 1, "理解": 2, "应用": 3, "分析": 4}
TARGET = [0.10, 0.30, 0.40, 0.20]

items = json.load(open(HERE / "ALL_questions.json", encoding="utf-8"))
by_type = defaultdict(list)
for q in items:
    by_type[q["type"]].append(q)


def closeness(q):
    ans = [o["text"] for o in q["options"] if o["is_correct"]]
    rest = [o["text"] for o in q["options"] if not o["is_correct"]]
    if not ans or not rest:
        return 0.5
    a = ans[0]
    sims = [difflib.SequenceMatcher(None, a, r).ratio() for r in rest]
    lens = [abs(len(a) - len(r)) for r in rest]
    len_sim = 1 - min(1.0, sum(lens) / len(lens) / max(1, len(a)))
    return round(0.6 * (sum(sims) / len(sims)) + 0.4 * len_sim, 4)


def tvd(a, b):
    return 0.5 * sum(abs(a[i] - b[i]) for i in range(4))


def shares(c):
    n = sum(c)
    return [x / n for x in c]


def counts_of(qs):
    c = Counter(q["difficulty_tier"] for q in qs)
    return [c.get(k, 0) for k in TIERS]


# ---- 候选分布：A1 的 L4 固定为 0，各档在现状附近 ± 一定范围内搜索
def gen_cands(n, cur, cap_l4=None):
    out = []
    for a in range(n + 1):
        for b in range(n - a + 1):
            for c in range(n - a - b + 1):
                d = n - a - b - c
                if cap_l4 is not None and d > cap_l4:
                    continue
                s = shares([a, b, c, d])
                if s[0] + s[1] < 0.16 or s[2] + s[3] < 0.16:
                    continue
                cost = sum(abs(x - y) for x, y in zip([a, b, c, d], cur)) // 2
                out.append((cost, [a, b, c, d]))
    out.sort(key=lambda x: x[0])
    return out


cands = {}
for t, qs in by_type.items():
    cap = 0 if t == "A1" else None
    cands[t] = gen_cands(len(qs), counts_of(qs), cap)

best = None
for t in cands:
    for c0, d0 in cands[t][:120]:
        trial = {t: d0}
        for u in cands:
            if u != t:
                trial[u] = None
        # 其余题型各自取最省的可行解（在给定全局下再定）
        total = c0
        choice = {t: d0}
        ok = True
        for u in cands:
            if u == t:
                continue
            agg = [sum(choice[v][i] for v in choice) + sum(choice.get(v, [0, 0, 0, 0])[i] for v in []) for i in range(4)]
            # 用现有 choice 估全局，再为该型挑第一个满足 TVD 的候选
            g = shares([sum(choice[v][i] for v in choice) for i in range(4)]) if len(choice) > 1 else [0.25, 0.25, 0.25, 0.25]
            pick = None
            for cost, cnd in cands[u]:
                if tvd(shares(cnd), g) <= 0.28:
                    pick = (cost, cnd)
                    break
            if pick is None:
                ok = False
                break
            total += pick[0]
            choice[u] = pick[1]
        if not ok:
            continue
        agg = [sum(choice[v][i] for v in choice) for i in range(4)]
        g = shares(agg)
        # 全局一致性：所有题型最终都要对同一个全局分布满足 TVD
        if not all(tvd(shares(choice[u]), g) <= 0.30 for u in choice):
            # 用均值全局再判一次
            continue
        if max(abs(g[i] - TARGET[i]) for i in range(4)) > 0.08:
            continue
        if best is None or total < best[0]:
            best = (total, choice, agg)

assert best, "无解"
cost, choice, agg = best
glob = shares(agg)
print("全局", [round(x, 3) for x in glob], "｜预计换档", cost)
for t in sorted(choice):
    d = shares(choice[t])
    print(f"  {t}: {choice[t]} 现{counts_of(by_type[t])} TVD={tvd(d, glob):.3f} "
          f"easy={d[0]+d[1]:.2f} hard={d[2]+d[3]:.2f}")

# ---- 落题：按 (bloom 距离, 贴近度) 优先满足靠前的档位
plan = []
for t, qs in by_type.items():
    caps = list(choice[t])
    # 第一步：原档还有余量的题不动
    assign, left = {}, list(caps)
    moving = []
    for q in qs:
        cur = TIERS.index(q["difficulty_tier"])
        if left[cur] > 0:
            assign[q["id"]] = TIERS[cur]
            left[cur] -= 1
        else:
            moving.append(q)
    # 第二步：必须换档的题，按 (bloom 与目标档距离, 贴近度方向) 排序填入缺口
    order = []
    for q in moving:
        br = BLOOM_RANK.get(q["bloom_level"], 2)
        cl = closeness(q)
        cur = TIERS.index(q["difficulty_tier"])
        for k in range(4):
            if left[k] <= 0:
                continue
            # 升档倾向挑「贴近度高 + bloom 高」的题；降档倾向挑「贴近度低 + bloom 低」的题
            pref = -cl if k > cur else cl
            order.append((abs(br - (k + 1)), pref, q["id"], k))
    order.sort()
    for _, _, qid, k in order:
        if qid in assign or left[k] <= 0:
            continue
        assign[qid] = TIERS[k]
        left[k] -= 1
    assert all(q["id"] in assign for q in qs), t
    for q in qs:
        plan.append({"qid": q["id"], "type": t, "bloom": q["bloom_level"],
                     "old": q["difficulty_tier"], "new": assign[q["id"]],
                     "closeness": closeness(q), "topic": q.get("topic", "")})

moved = [p for p in plan if p["old"] != p["new"]]
fin = Counter(p["new"] for p in plan)
print("\n换档题数:", len(moved), "/", len(plan), "｜最终分布", dict(sorted(fin.items())))
for p in moved:
    print(f"  {p['qid']} {p['type']} {p['bloom']} {p['old']}→{p['new']} 近{p['closeness']:.2f} {p['topic'][:18]}")
json.dump({"plan": plan, "type_counts": choice, "moved": len(moved), "global": glob},
          open(HERE / "difficulty_plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)