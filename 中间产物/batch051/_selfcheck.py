import importlib.util, pathlib, re
ROOT = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork")
spec = importlib.util.spec_from_file_location("rc", ROOT / "中间产物" / "batch050" / "_build" / "review_content.py")
rc = importlib.util.module_from_spec(spec); spec.loader.exec_module(rc)
md = (ROOT / "最终产物" / "batch051" / "传染病学_教师重点浓缩版_主复习资料.md").read_text(encoding="utf-8")

def norm(s):
    return s.replace("<", "\uFF1C").replace(">", "\uFF1E").replace(" ", "").replace("\u3000", "")

nmd = norm(md)
miss = []
for i, kp in enumerate(rc.KP, 1):
    if norm(kp) not in nmd:
        miss.append(i)
print("total", len(rc.KP), "missing", miss)
# 模块结构自检
for tag in ["## 科目导航：", "## 使用指南", "📐 疾病谱系总览", "## 模块速览地图", "🗺️ 跨模块概念地图"]:
    print(tag, tag in md)
for i in range(1, 9):
    sec = re.search(rf"## 模块0{i}：", md)
    print(f"M0{i}", bool(sec))
print("表数", md.count("\n|---"), "callout", len(re.findall(r"> \[!(WARNING|TIP|INFO|SUCCESS|NOTE)\]", md)), "展开", md.count("#### 🔬 展开"))
print("星号粗体", len(re.findall(r"\*\*", md)), "单星", len(re.findall(r"(?<!\*)\*(?!\*)", md)))
