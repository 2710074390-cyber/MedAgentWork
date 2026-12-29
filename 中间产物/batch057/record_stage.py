# -*- coding: utf-8 -*-
"""batch057 阶段血缘五元组与步骤登记（沿用项目 ws.add_lineage 官方接口）。"""
import hashlib, os, sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE / "scripts"))
import workflow_state as ws
from pipeline_config import config_hash

BATCH = "batch057"
STAGES = {
    "agent2": ("输入素材/康复医学/康复医学_教师重点_锚定清单_20261229.md", "中间产物/batch057/ALL_questions.json", ".dsh/skills/medgen/SKILL.md", "MedGen_current_prompt"),
    "agent3": ("中间产物/batch057/ALL_questions.json", "质检报告/batch057/A3_质检报告.json", ".dsh/skills/medqc/SKILL.md", "MedQC_current_prompt"),
    "agent4": ("中间产物/batch057/ALL_questions.json", "最终产物/batch057/ALL_questions_FIXED.json", ".dsh/skills/medfix/SKILL.md", "MedFix_current_prompt"),
    "agent5": ("最终产物/batch057/ALL_questions_FIXED.json", "Obsidian产物/教师重点浓缩版/康复医学_教师重点浓缩版_主复习资料.md", ".dsh/skills/medreview/SKILL.md", "medreview@2026-12-29"),
}

def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def record(stage):
    inp_rel, art_rel, prm_rel, pver = STAGES[stage]
    inp, art, prm = BASE / inp_rel, BASE / art_rel, BASE / prm_rel
    assert art.exists(), f"missing artifact {art}"
    state, err = ws.load_state()
    assert err is None, err
    ws.add_lineage(
        state, BATCH, stage, art_rel, hashlib.md5(art.read_bytes()).hexdigest(),
        model="kimi-k3.2-flash", prompt_version=pver,
        prompt_sha256=sha256(prm), model_id="kimi-k3.2-flash",
        config_hash=config_hash(), input_hash=sha256(inp), artifact_sha256=sha256(art),
        strict=True,
    )
    if stage == "agent4":
        state[BATCH]["steps"]["AGENT4"]["output"] = "AGENT4_追溯日志.json"
        state[BATCH]["steps"]["AGENT4"]["trace_log"] = f"最终产物/{BATCH}/AGENT4_追溯日志.json"
    ws.save_state(state)
    print(f"recorded {stage}: artifact_sha256={sha256(art)[:16]}... steps keys={list(state[BATCH]['steps'].keys())}")

if __name__ == "__main__":
    record(sys.argv[1])
