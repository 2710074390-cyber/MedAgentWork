# -*- coding: utf-8 -*-
"""生成 TKC 复习资料的两个附录（HC-9 术语同义异名对照 / HC-10·11 页码索引）。

纪律：
  * 术语对只收正文里真实出现过的组合（教材用名与异名都能在该条卡片段落里逐字找到），
    找不到的一律丢弃并打印——不凭印象补别名；
  * 页码取卡头 `（第N条｜Pxxx）` 的既有真实页码，不新造；
  * 页码索引把 118 条按模块列全，作为 HC-10/11 的可机械核对清单。
"""
import json
import re
from pathlib import Path

MD = Path("复习资料/外科学教师重点版/外科学（二）教师重点版_TKC_主复习资料.md")
CARDS = json.loads(Path("中间产物/batch055/md_cards.json").read_text(encoding="utf-8"))
CARD_BY_KP = {c["keypoint"]: c for c in CARDS}
text = MD.read_text(encoding="utf-8")
if "## 附录五" in text:
    text = text.split("## 附录五")[0].rstrip()

HEAD_RE = re.compile(r"^####\s.*?（第(\d+)条｜P(\d+)）\s*$", re.M)
marks = [(int(m.group(1)), m.start()) for m in HEAD_RE.finditer(text)]
seg = {}
for i, (kp, pos) in enumerate(marks):
    end = marks[i + 1][1] if i + 1 < len(marks) else len(text)
    seg[kp] = re.sub(r"\s+", "", text[pos:end])

# (教材用名, 同义/异名或缩写, 条号, 一句话区分)
CURATED = [
    ("张力性气胸", "高压性气胸", 4, "胸膜腔压力持续高于大气压，教材正文「又称为高压性气胸」"),
    ("进行性血胸", "持续大量出血所致胸膜腔积血", 5, "判定看引流血量与休克是否持续加重，需开胸探查"),
    ("鳞状细胞癌", "鳞癌", 6, "肺癌最常见类型，多为中央型，与吸烟关系密切"),
    ("肠管壁疝", "Richter 疝", 24, "仅肠管壁一部分疝入疝囊，可不出现完全性梗阻"),
    ("假性复发疝", "遗留疝、新发疝", 25, "遗留疝初次未发现，新发疝解剖部位与初次不同"),
    ("肝细胞癌", "肝癌", 52, "原发性肝癌占 90% 的组织学类型"),
    ("胆囊三角", "Calot 三角", 54, "胆囊管、肝总管、肝下缘围成，术中辨认胆囊动脉"),
    ("螺旋状皱襞", "Heister 瓣", 54, "胆囊颈黏膜皱襞，结石易嵌顿处"),
    ("脐周瘀斑", "Cullen 征", 64, "急性胰腺炎出血征象，与 Grey Turner 征同属胰周出血外溢"),
    ("血栓闭塞性脉管炎", "TAO、Buerger 病", 68, "累及四肢中小动静脉的节段性炎性闭塞，青年男性吸烟者多见"),
    ("开放性肾损伤", "穿透性损伤", 75, "有创口与外界相通，枪弹刀刃致伤为主"),
    ("闭合性肾损伤", "钝性损伤", 75, "腰部撞击、挤压等钝性暴力致伤"),
    ("泌尿系统结石", "尿石症", 80, "上尿路（肾、输尿管）与下尿路（膀胱、尿道）结石的统称"),
    ("非肌层浸润性膀胱癌", "NMIBC", 84, "T2 期以下，经尿道切除加膀胱灌注为主"),
    ("肌层浸润性膀胱癌", "MIBC", 84, "T2 期及以上，需根治性膀胱切除"),
    ("肾细胞癌", "RCC、肾癌", 85, "占肾恶性肿瘤 85%，透明细胞癌最常见"),
    ("创伤性骨化性肌炎", "损伤性骨化", 97, "关节附近骨折后骨膜下血肿机化骨化，肘关节多见"),
    ("脊柱结核", "结核性脊柱炎", 115, "占骨与关节结核首位，绝大多数位于椎体"),
]

rows, dropped = [], []
for main, alias, kp, note in CURATED:
    s = seg.get(kp, "")
    if not s:
        dropped.append((main, f"第{kp}条无卡片段落"))
        continue
    missing = [t for t in [main] + [a.strip() for a in alias.replace("、", ",").split(",") if a.strip()]
               if re.sub(r"\s+", "", t) not in s]
    if missing:
        dropped.append((main, "该条未出现：" + "、".join(missing)))
        continue
    card = CARD_BY_KP.get(kp)
    if not card:
        dropped.append((main, "无卡头页码"))
        continue
    rows.append({"main": main, "alias": alias, "kp": kp, "page": card["page"],
                 "module": card["module"], "note": note})

print("收录术语对", len(rows), "｜丢弃", len(dropped))
for d in dropped:
    print("  丢弃", d)

lines5 = ["", "## 附录五 术语同义异名对照（HC-9）", "",
          "> 只收正文里两侧都逐字出现过的组合：左列是《外科学》第 10 版用的名，右列是同一事物在真题、教师原文和临床口语里的叫法或缩写。"
          "页码就是该术语所在卡片的教材页，可直接翻页核对；正文没出现过的别名一概不收，避免把「听起来像」的叫法混进考点。", "",
          "| 教材用名 | 同义/异名·缩写 | 条号 | 教材页 | 一句话区分 |",
          "|---|---|---|---|---|"]
for r in sorted(rows, key=lambda x: (x["module"], x["kp"])):
    lines5.append(f"| {r['main']} | {r['alias']} | 第{r['kp']}条 | P{r['page']} | {r['note']} |")

lines6 = ["", "## 附录六 页码索引：118 条 → 教材页（HC-10／HC-11）", "",
          "> 教材：《外科学》第 10 版（陈孝平、汪建平、赵继宗主编）。页码是卡头标注的原书印刷页，"
          f"118 条落点覆盖 P{min(c['page'] for c in CARDS)}–P{max(c['page'] for c in CARDS)}。"
          "同模块内页码基本连续，跳号处即独立考点（如 M01 的纵隔肿瘤、M12 的脊柱骨折搬运）。", ""]
by_mod = {}
for c in CARDS:
    by_mod.setdefault(c["module"], {"name": c["module_name"], "cards": []})["cards"].append(c)
for mod in sorted(by_mod):
    info = by_mod[mod]
    pages = [c["page"] for c in info["cards"]]
    lines6 += [f"### M{mod:02d} {info['name']}（{len(info['cards'])} 条｜P{min(pages)}–P{max(pages)}）", "",
               "| 条号 | 考点 | 层级 | 教材页 |", "|---|---|---|---|"]
    for c in sorted(info["cards"], key=lambda x: x["keypoint"]):
        lines6.append(f"| 第{c['keypoint']}条 | {c['title']} | {c['level']} | P{c['page']} |")
    lines6.append("")

out = text.rstrip() + "\n" + "\n".join(lines5 + ["", "---"] + lines6)
MD.write_text(out, encoding="utf-8")
print("写入完成：", len(out), "字符")
Path("中间产物/batch055/appendices_stat.json").write_text(json.dumps(
    {"pairs": len(rows), "dropped": dropped, "cards": len(CARDS)}, ensure_ascii=False, indent=1),
    encoding="utf-8")