import importlib.util, pathlib, json
ROOT = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork")
spec = importlib.util.spec_from_file_location("crd", ROOT / "scripts" / "check_review_detail.py")
crd = importlib.util.module_from_spec(spec); spec.loader.exec_module(crd)
md = (ROOT / "最终产物" / "batch051" / "传染病学_教师重点浓缩版_主复习资料.md").read_text(encoding="utf-8")
cards, modules = crd.parse_cards(md)
th = crd.load_thresholds("release_teacher_keypoint_condensed", ROOT / "scripts" / "quality_policy.json")
print("cards", len(cards), "modules", len(modules))
for c in cards:
    a = crd.analyze_card_condensed(c, th)
    if not a["pass"]:
        print("CARD-FAIL", a["module"], a["title"][:46], a["chars"], a["missing_slots"], a["deficits"])
for m in modules:
    own = [c for c in cards if c["module"] == m["id"]]
    am = crd.analyze_module_condensed(m, own)
    if not am["pass"]:
        print("MOD-FAIL", m["id"], am["missing_blocks"], am["tables"], am["callouts"], am["expand_blocks"])
ev = crd.evaluate_condensed(cards, modules, th, md)
print("status", ev["summary"].get("status"), "overall", ev["summary"].get("overall"))
print("blocking", ev.get("blocking"))
print("warnings", ev.get("warnings")[:6])
