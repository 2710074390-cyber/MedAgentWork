# -*- coding: utf-8 -*-
"""构建 m01/m02 并跑 learning_value 门禁，打印非 PASS 项。"""
import json, sys, importlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))
sys.path.insert(0, str(HERE.parent.parent / "scripts"))
import build_bank
from check_learning_value import check_item

build_bank.build([1, 2], out_name="_tmp_lv.json")
data = json.loads((HERE / "_tmp_lv.json").read_text(encoding="utf-8"))
fails = 0
for q in data:
    r = check_item(q)
    if r["issues"]:
        fails += 1
        print(f"[{r['status']}] {q['id']}")
        for i in r["issues"]:
            print("   -", i["rule"], i["detail"])
print(f"\n共 {len(data)} 题，有 issues {fails} 题")
(HERE / "_tmp_lv.json").unlink(missing_ok=True)
