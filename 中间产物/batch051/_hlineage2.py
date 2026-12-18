import json, pathlib, datetime

ROOT = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork")
p = ROOT / "workflow_state.json"
state = json.loads(p.read_text(encoding="utf-8"))
b = state["batch051"]
b["final_review"] = {
    "hc9_terminology_appendix": "OK｜附录F 术语同义异名对照表 27 组（证据 reports/validate/hc_final_batch051.json）",
    "hc10_page_authenticity": "OK｜无页码占位符（0 处）；教材页码引用 77 处 / 38 个唯一页；全部落在 P2–P320 内",
    "hc11_outline_page_marking": "OK｜32/32 张卡均标注教材页码（（第X条｜教材P..））",
    "json_valid": True,
    "checked_by": "中间产物/batch051/_hc_final.py",
    "checked_at": datetime.datetime.now().isoformat(timespec="seconds"),
}
p.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
print("ok")
