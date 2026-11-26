import importlib.util, re, pathlib, sys

ROOT = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork")
SHARD = ROOT / "中间产物" / "batch051" / "tkc"
OUT = ROOT / "最终产物" / "batch051"

spec = importlib.util.spec_from_file_location("rc", ROOT / "中间产物" / "batch050" / "_build" / "review_content.py")
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)
KP = rc.KP
assert len(KP) == 40, len(KP)

parts = ["head.md"] + [f"M0{i}.md" for i in range(1, 9)] + ["appendix.md"]
text = "\n\n".join((SHARD / p).read_text(encoding="utf-8").rstrip() + "\n" for p in parts)

missing = []

def esc(s):
    # 保护尖括号：KP 原文里 PTA<40% 之类会被 HTML 标签清洗规则吞掉，换全角（不改变字符含义）
    return s.replace("<", "\uFF1C").replace(">", "\uFF1E")

def sub(m):
    n = int(m.group(1))
    if not (1 <= n <= 40):
        missing.append(n)
        return m.group(0)
    return esc(KP[n - 1])

text = re.sub(r"\{\{K(\d+)\}\}", sub, text)
left = re.findall(r"\{\{K\d+\}\}", text)
if left:
    print("UNRESOLVED", left[:10]); sys.exit(1)

text = re.sub(r"\n{3,}", "\n\n", text)
text = text.rstrip() + "\n"

OUT.mkdir(parents=True, exist_ok=True)
target = OUT / "传染病学_教师重点浓缩版_主复习资料.md"
target.write_text(text, encoding="utf-8")
print("chars", len(text), "lines", text.count("\n"))
print("K refs", len(re.findall(r"（第\d+条）", text)))
