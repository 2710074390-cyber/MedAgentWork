# -*- coding: utf-8 -*-
"""把 driver 已写进回执链的 GATE-A2/A5/LV 结论同步进 workflow_state.gate_results。

signoff_batch.py 只读 gate_results（不读回执链），缺 GATE-A2 就拒绝签收。
这里不新造结论：逐条取 _gate_ledger.json 里该阶段最后一条 driver 回执
（verdict/ts/hash），写明来源，便于审计。
"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
ledger = json.loads((BASE / "最终产物/batch055/_gate_ledger.json").read_text(encoding="utf-8"))
state_path = BASE / "workflow_state.json"
d = json.loads(state_path.read_text(encoding="utf-8"))
b = d["batch055"]
gates = b.setdefault("gate_results", {})

mapping = {
    "GATE-A2": ("a2", "validate 0 FAIL + 批次规则 X1/X7/X8/X10/X11/X12 全 PASS（driver a2）"),
    "GATE-LV": ("lv", "check_learning_value PASS 271 / WARN 29 / FAIL 0（driver lv）"),
    "GATE-A5": ("a5", "重点覆盖 118/118 + 复习资料详细度 PASS（driver a5）"),
    "GATE-R2": ("r2", "quality_gate r2 advisory + 全量回归 597 通过 / 0 失败（driver r2）"),
    "GATE-R3": ("r3", "quality_gate r3 enforce PASS（driver r3）"),
    "GATE-R4": ("r4", "quality_gate r4 --commit PASS（driver r4）"),
}

for gate, (stage, why) in mapping.items():
    stamps = [s for s in ledger["stamps"] if s.get("stage") == stage]
    if not stamps:
        continue
    last = stamps[-1]
    gates[gate] = {
        "status": "PASS" if last.get("verdict") == "PASS" else str(last.get("verdict")),
        "reason": why,
        "checked_at": last.get("ts"),
        "evidence": {"ledger_seq": last.get("seq"), "stamp_hash": last.get("hash"),
                     "source": "最终产物/batch055/_gate_ledger.json"},
    }

state_path.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
print("gate_results:", json.dumps({k: v["status"] for k, v in gates.items()}, ensure_ascii=False))