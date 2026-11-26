import hashlib, json, pathlib, sys, datetime
ROOT = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork")
sys.path.insert(0, str(ROOT / "scripts"))


def sha(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


from pipeline_config import config_hash  # noqa: E402

rule = ROOT / "docs/教师重点浓缩版_生成规则_v1.0.md"
artifact = ROOT / "最终产物/batch051/传染病学_教师重点浓缩版_主复习资料.md"
anchor = ROOT / "输入素材/大四上/传染病学/传染病学_教师重点_锚定清单_20261126.md"

p = ROOT / "workflow_state.json"
state = json.loads(p.read_text(encoding="utf-8"))
b = state["batch051"]
old = b.get("lineage") if isinstance(b.get("lineage"), dict) else {}
if isinstance(old, dict) and old:
    # 之前登记时把 lineage 写成了「来源说明」对象，挪到独立键，lineage 只放五元组记录
    b["lineage_source_note"] = old

b["lineage"] = [{
    "stage": "agent5_DONE",
    "prompt_version": "TKC_v1.0_教师重点浓缩版生成规则",
    "prompt_sha256": sha(rule),
    "model_id": "doubao-main",
    "config_hash": config_hash(),
    "input_file": str(anchor.relative_to(ROOT)).replace("\\", "/"),
    "input_hash": sha(anchor),
    "artifact_file": str(artifact.relative_to(ROOT)).replace("\\", "/"),
    "artifact_sha256": sha(artifact),
    "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
}]
p.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(b["lineage"], ensure_ascii=False, indent=1))
