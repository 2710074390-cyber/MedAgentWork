# -*- coding: utf-8 -*-
"""为 batch055 记录阶段血缘与步骤状态（写 workflow_state.json）。

用法：
  python 中间产物/batch055/record_stage.py agent2
  python 中间产物/batch055/record_stage.py agent3
  python 中间产物/batch055/record_stage.py agent4
  python 中间产物/batch055/record_stage.py agent5

血缘五元组全部来自实测字节：
  prompt_sha256  = 该阶段角色 SKILL.md 的 sha256
  model_id       = doubao-main（实际执行模型族）
  config_hash    = pipeline_config.config_hash()
  input_hash     = 输入产物 sha256
  artifact_sha256= 本阶段产物 sha256
"""
import hashlib
import io
import json
import os
import sys

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(BASE, "scripts"))
import workflow_state as ws  # noqa: E402
from pipeline_config import config_hash  # noqa: E402

BATCH = "batch055"

STAGES = {
    "agent2": {
        "input": "输入素材/大四上/外科学/外科学（二）_教师重点_锚定清单_20261218.md",
        "artifact": "中间产物/batch055/ALL_questions.json",
        "prompt": ".dsh/skills/medgen/SKILL.md",
        "prompt_version": "MedGen_current_prompt",
    },
    "agent3": {
        "input": "中间产物/batch055/ALL_questions.json",
        "artifact": "质检报告/batch055/A3_质检报告.json",
        "prompt": ".dsh/skills/medqc/SKILL.md",
        "prompt_version": "MedQC_current_prompt",
    },
    "agent4": {
        "input": "中间产物/batch055/ALL_questions.json",
        "artifact": "最终产物/batch055/ALL_questions_FIXED.json",
        "prompt": ".dsh/skills/medfix/SKILL.md",
        "prompt_version": "MedFix_current_prompt",
    },
    "agent5": {
        "input": "最终产物/batch055/ALL_questions_FIXED.json",
        "artifact": "复习资料/外科学教师重点版/外科学（二）教师重点版_TKC_主复习资料.md",
        "prompt": ".dsh/skills/medreview/SKILL.md",
        "prompt_version": "MedReview_current_prompt",
    },
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    stage = sys.argv[1]
    cfg = STAGES[stage]
    for k in ("input", "artifact", "prompt"):
        p = os.path.join(BASE, cfg[k])
        if not os.path.exists(p):
            raise SystemExit(f"缺少 {k}: {p}")

    inp = os.path.join(BASE, cfg["input"])
    art = os.path.join(BASE, cfg["artifact"])
    prm = os.path.join(BASE, cfg["prompt"])

    state, err = ws.load_state()
    if state is None:
        raise SystemExit(f"workflow_state 读取失败: {err}")
    ws.add_lineage(
        state, BATCH, stage, cfg["artifact"], hashlib.md5(open(art, "rb").read()).hexdigest(),
        model="doubao-main", prompt_version=cfg["prompt_version"],
        prompt_sha256=sha256(prm), model_id="doubao-main",
        config_hash=config_hash(), input_hash=sha256(inp), artifact_sha256=sha256(art),
        strict=True,
    )
    ws.save_state(state)

    st, _err = ws.load_state()[0], None
    st = st[BATCH]
    last = st["lineage"][-1]
    print(f"recorded {stage}: step={st['steps'][stage.upper()]['status']} "
          f"batch_status={st['status']}")
    print(json.dumps({k: last[k] for k in ws.LINEAGE_FIELDS}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()