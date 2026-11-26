import pathlib, re
D = pathlib.Path(r"C:\Users\38063\Desktop\MedAgentWork\中间产物\batch051\tkc")
for i in range(1, 9):
    mod = D / f"M0{i}.md"
    ext = D / f"ext_M0{i}.md"
    if not ext.exists():
        print("skip", i); continue
    t = mod.read_text(encoding="utf-8")
    marker = "### 🧠 因果链"
    assert marker in t, mod
    e = ext.read_text(encoding="utf-8").strip()
    if "#### 📖 深讲 · 感染的完整过程" in t:
        print("already applied", i); continue
    t = t.replace(marker, e + "\n\n" + marker, 1)
    mod.write_text(t, encoding="utf-8")
    print("applied", mod.name, len(e))
