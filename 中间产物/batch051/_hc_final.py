import json, re, pathlib, sys

ROOT = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork")
sys.path.insert(0, str(ROOT / "scripts"))
import kc_registry as kc

md = ROOT / "最终产物/batch051/传染病学_教师重点浓缩版_主复习资料.md"
text = md.read_text(encoding="utf-8")
cards = kc.parse_review_cards(text)

# HC-9：术语同义异名附录
gloss_start = text.find("## 附录F：术语同义异名对照表")
gloss_rows = 0
if gloss_start >= 0:
    gloss_rows = len(re.findall(r"^\|[^|\n]+\|[^|\n]+\|", text[gloss_start:gloss_start + 6000], re.M)) - 2

# HC-10：页码真实性（无占位符，且每张卡都有页码）
placeholders = re.findall(r"P[xX？?]{1,3}|P\.{2,}|待补|TBD", text)
pages = [int(p) for p in re.findall(r"教材P(\d+)", text)]
cards_with_pages = sum(1 for c in cards if c.get("pages"))

# HC-11：大纲/教材来源页码标注
out_of_range = sorted({p for p in pages if p < 2 or p > 320})

report = {
    "batch": "batch051",
    "artifact": str(md.relative_to(ROOT)).replace("\\", "/"),
    "hc9_terminology_rows": gloss_rows,
    "hc9_present": gloss_start >= 0,
    "hc10_placeholder_hits": len(placeholders),
    "hc10_page_refs": len(pages),
    "hc10_unique_pages": len(set(pages)),
    "hc10_cards_with_pages": f"{cards_with_pages}/{len(cards)}",
    "hc10_pages_out_of_range": out_of_range,
    "hc11_outline_page_marking": f"每张卡标注教材页码 {cards_with_pages}/{len(cards)}",
}
report["hc9"] = "OK" if report["hc9_present"] and gloss_rows >= 15 else "FAIL"
report["hc10"] = "OK" if not placeholders and cards_with_pages == len(cards) and not out_of_range else "FAIL"
report["hc11"] = "OK" if cards_with_pages == len(cards) else "FAIL"

out = ROOT / "reports/validate/hc_final_batch051.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=1))
