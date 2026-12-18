import re, pathlib
ROOT = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork")
md = (ROOT / "最终产物" / "batch051" / "传染病学_教师重点浓缩版_主复习资料.md").read_text(encoding="utf-8")
lines = md.splitlines()

def eff(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\[!(\w+)\]", "", s)
    s = re.sub(r"[\s\u3000]", "", s)
    s = re.sub(r"[|>#`\-—*]", "", s)
    return len(s)

blocks = re.split(r"(?m)^## 模块(\d+)：", md)
mods = []
for i in range(1, len(blocks), 2):
    body = blocks[i + 1]
    num = int(blocks[i])
    tables = len(re.findall(r"(?m)(?:^\|.*\|\s*\n){2,}", body))
    callouts = len(re.findall(r"> \[!(WARNING|TIP|INFO|SUCCESS|NOTE)\]", body))
    expand = len(re.findall(r"(?m)^#### 🔬 展开", body))
    mods.append((num, eff(body), tables, callouts, expand))

for m in mods:
    flag = ""
    if m[2] < 2 or m[3] < 4 or m[4] < 2:
        flag = "  <== RHYTHM"
    print(f"M{m[0]:02d} chars={m[1]:5d} tables={m[2]} callouts={m[3]} expand={m[4]}{flag}")

cards = []
cur = None
for line in lines:
    mm = re.match(r"^####\s+(.+)$", line)
    if mm:
        h = mm.group(1)
        if h.startswith("🔬 展开") or h.startswith("🌳"):
            continue
        tier = "core" if ("🔴" in h or "掌握级" in h) else ("familiar" if ("🟡" in h or "熟悉级" in h) else "aware")
        kps = []
        km = re.search(r"[（(]第\s*([0-9、,，/]+)\s*条", h)
        if km:
            kps = [int(x) for x in re.split(r"[、,，/]", km.group(1)) if x.strip().isdigit()]
        cur = {"h": h, "tier": tier, "kps": kps, "body": ""}
        cards.append(cur)
    elif cur:
        cur["body"] += line + "\n"

need = {"core": 600, "familiar": 320, "aware": 140}
for c in cards:
    n = eff(c["body"])
    ok = n >= need[c["tier"]]
    anchor = bool(re.search(r"📌\s*重点原文[（(]第\s*(\d+)\s*条", c["body"]))
    page = bool(re.search(r"P\d+", c["body"]))
    why = "为什么重要" in c["body"]
    first = "第一性原理" in c["body"]
    print(f"{c['tier']:8s} {n:5d}/{need[c['tier']]:4d} {'OK ' if ok else 'LOW'} anchor={anchor} page={page} why={why} first={first} kp={c['kps']} {c['h'][:40]}")
