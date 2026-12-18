# -*- coding: utf-8 -*-
"""复习资料分片自检（单模块）：锚点逐字、件套齐全、卡片字数、模板复读。

用法:
  python check_frag.py M03          # 也可以一次给多个: M03 M04
退出码 0 = 全部达标。
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
KP_FILE = BASE / "输入素材" / "大四上" / "外科学" / "外科学（二）_教师重点_锚定清单_20261218.md"
RANGE = {"M01": (1, 12), "M02": (13, 20), "M03": (21, 25), "M04": (26, 29), "M05": (30, 37),
         "M06": (38, 50), "M07": (51, 62), "M08": (63, 67), "M09": (68, 74), "M10": (75, 89),
         "M11": (90, 93), "M12": (94, 118)}
CORE_MIN, FAM_MIN, AWA_MIN = 600, 320, 140


def load_kp():
    txt = KP_FILE.read_text(encoding="utf-8")
    out = {}
    for ln in txt.splitlines():
        m = re.match(r"^\s*(\d+)\.\s*(.+)$", ln)
        if m:
            out[int(m.group(1))] = m.group(2).strip()
    return out


def norm(s):
    return re.sub(r"[\s，。；：、,.;:!?！？\"'“”‘’（）()【】\[\]《》<>·\-—–…～~]+", "", s or "")


KP = load_kp()


def check(mod: str) -> list[str]:
    p = HERE / "review_frag" / f"{mod}.md"
    p = p if p.exists() else HERE / "review_frag" / f"{mod.lower()}.md"
    if not p.exists():
        return [f"{mod}: 分片文件不存在 review_frag/{mod}.md"]
    t = p.read_text(encoding="utf-8")
    issues = []
    lo, hi = RANGE[mod]

    if not re.search(rf"^## 模块\d+：.*（{mod}）", t, re.M):
        issues.append(f"{mod}: 缺模块标题 `## 模块N：…（{mod}）｜教师重点第 a–b 条｜约 X 分钟`")

    anchors = {int(m.group(1)): m.group(2).strip() for m in
               re.finditer(r"📌\s*重点原文（第\s*(\d+)\s*条）[:：]\s*(.*)$", t, re.M)}
    missing = [k for k in range(lo, hi + 1) if k not in anchors]
    if missing:
        issues.append(f"{mod}: 缺锚点条号 {missing}")
    bad_text = []
    for k, txt in anchors.items():
        if k in KP and norm(txt) != norm(KP[k]):
            bad_text.append(f"第{k}条 锚点与清单不一致：写「{txt}」/清单「{KP[k]}」")
    if bad_text:
        issues.append(f"{mod}: " + "；".join(bad_text[:4]))

    # 卡片
    heads = [(m.start(), m.group(0).strip()) for m in
             re.finditer(r"(?m)^####\s+.*$", t)]
    cards = []
    for i, (pos, head) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(t)
        body = t[pos:end]
        if "🔴" in head or "掌握级" in head:
            tier = "core"
        elif "🟡" in head or "熟悉级" in head:
            tier = "fam"
        elif "🟢" in head or "了解级" in head:
            tier = "awa"
        else:
            continue
        chars = len(norm(re.sub(r"(?m)^####.*$", "", body)))
        cards.append((tier, head, chars))
    if not cards:
        issues.append(f"{mod}: 未解析到考点块（#### 🔴 【掌握级】…）")
    lim = {"core": CORE_MIN, "fam": FAM_MIN, "awa": AWA_MIN}
    short = [f"{c[1][:24]}（{c[2]}字<{lim[c[0]]}）" for c in cards if c[2] < lim[c[0]]]
    if short:
        issues.append(f"{mod}: 字数不足卡片 {len(short)} 张：" + "；".join(short[:4]))
    n_core = sum(1 for c in cards if c[0] == "core")
    need_core = max(1, round((hi - lo + 1) * 0.6))
    if n_core < need_core:
        issues.append(f"{mod}: 掌握级块 {n_core} < 下限 {need_core}")

    n_tbl = len(re.findall(r"(?m)^\|\s*[-: ]+\|", t))
    if n_tbl < 2:
        issues.append(f"{mod}: 表格 {n_tbl} < 2")
    callouts = re.findall(r"(?m)^>\s*\[!(\w+)\]", t)
    if len(callouts) < 4:
        issues.append(f"{mod}: Callout {len(callouts)} < 4")
    if len(set(callouts)) < 3:
        issues.append(f"{mod}: Callout 类型 {sorted(set(callouts))} < 3 种")
    if t.count("#### 🔬 展开") < 2:
        issues.append(f"{mod}: 展开块 {t.count('#### 🔬 展开')} < 2")

    if "### 🧩 前置知识检查" not in t:
        issues.append(f"{mod}: 缺前置知识检查")
    if "### 🎯 高收益摘要" not in t:
        issues.append(f"{mod}: 缺高收益摘要")
    if "### 📋 结构化笔记" not in t:
        issues.append(f"{mod}: 缺结构化笔记")
    if "### 🔄 主动回忆" not in t:
        issues.append(f"{mod}: 缺主动回忆")
    else:
        blank = len(re.findall(r"《[^》]+》", t))
        if blank < 8:
            issues.append(f"{mod}: 主动回忆填空 {blank} < 8")
    if "### 🧠 因果链" not in t:
        issues.append(f"{mod}: 缺因果链")

    # 摘要条数
    summ = re.findall(r"(?m)^-\s+.*〔第\s*\d+\s*条〕", t)
    if not summ:
        issues.append(f"{mod}: 高收益摘要缺〔第X条〕尾巴")
    elif len(summ) > 8:
        issues.append(f"{mod}: 带〔第X条〕的条目 {len(summ)} 条（摘要 ≤5 条，其余应在正文）")

    # 页码
    pages = re.findall(r"P(\d+)", t)
    if not pages:
        issues.append(f"{mod}: 全文无页码")
    elif len(set(pages)) == 1 and len(pages) > 3:
        issues.append(f"{mod}: 全文同一页码 P{pages[0]}（占位）")

    # 模板复读
    long_lines = [ln.strip() for ln in t.splitlines() if len(re.sub(r"[#>*|\-\s]", "", ln)) >= 40]
    dup = [s for s, n in Counter(long_lines).items() if n >= 8]
    if dup:
        issues.append(f"{mod}: 长句重复 ≥8 次：" + dup[0][:30])
    for bad in ("**", "<details>", "```mermaid", "考试落点：本题组常以"):
        if bad in t:
            issues.append(f"{mod}: 出现禁用元素 {bad}")

    print(f"--- {mod}: {len(t)} 字符, 卡片 {len(cards)}（掌握 {n_core}）, 表 {n_tbl}, "
          f"Callout {len(callouts)}/{len(set(callouts))} 型, 锚点 {len(anchors)}")
    return issues


def main() -> int:
    mods = [a.upper() for a in sys.argv[1:]] or sorted(RANGE)
    all_issues = []
    for m in mods:
        all_issues += check(m)
    if all_issues:
        print("\n[问题]")
        for i in all_issues:
            print(" -", i)
        print(f"\n结论: FAIL（{len(all_issues)} 项）")
        return 1
    print("\n结论: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())