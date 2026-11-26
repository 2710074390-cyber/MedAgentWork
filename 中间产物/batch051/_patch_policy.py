import json, pathlib
p = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork\scripts\quality_policy.json")
d = json.loads(p.read_text(encoding="utf-8"))
pr = d["profiles"] if "profiles" in d else d
cond = pr["release_teacher_keypoint_condensed"]
base = pr["release_teacher_keypoint"]["thresholds"]
added = []
for k, v in base.items():
    if k not in cond["thresholds"] and not k.startswith("review_detail_"):
        cond["thresholds"][k] = v
        added.append(k)
# 浓缩版无「逐卷条目」概念，review_items 相关阈值不适用
cond["thresholds"].pop("review_items_min_total", None)
cond["thresholds"].pop("review_keypoint_min", None)
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("added", added)
print("total", len(cond["thresholds"]))
