# -*- coding: utf-8 -*-
"""题库 MD → 可打印 HTML（不依赖 markdown 库），供 Edge headless 打印成 PDF。"""
import html
import re
import sys
from pathlib import Path

SRC = Path(sys.argv[1])
DST = Path(sys.argv[2])

lines = SRC.read_text(encoding="utf-8").split("\n")
out = []


def inline(s):
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
    s = s.replace("✅", '<span class="ok">✅</span>')
    return s


in_quote = False
in_list = False
for raw in lines:
    ln = raw.rstrip()
    if ln.startswith("> "):
        if not in_quote:
            out.append('<blockquote class="q">')
            in_quote = True
        out.append(f"<p>{inline(ln[2:])}</p>")
        continue
    if ln == ">":
        if not in_quote:
            out.append('<blockquote class="q">')
            in_quote = True
        out.append("<p class='sp'></p>")
        continue
    if in_quote:
        out.append("</blockquote>")
        in_quote = False
    if in_list and not ln.startswith("- "):
        out.append("</ul>")
        in_list = False
    if ln.startswith("- "):
        if not in_list:
            out.append("<ul>")
            in_list = True
        out.append(f"<li>{inline(ln[2:])}</li>")
        continue
    if not ln.strip():
        continue
    if ln.startswith("### "):
        out.append(f"<h3>{inline(ln[4:])}</h3>")
    elif ln.startswith("## "):
        out.append(f"<h2>{inline(ln[3:])}</h2>")
    elif ln.startswith("# "):
        out.append(f"<h1>{inline(ln[2:])}</h1>")
    elif ln.strip() == "---":
        out.append('<hr class="sep"/>')
    else:
        out.append(f"<p>{inline(ln)}</p>")
if in_quote:
    out.append("</blockquote>")
if in_list:
    out.append("</ul>")

CSS = """
@page { size: A4; margin: 16mm 14mm; }
body { font-family: 'Microsoft YaHei','Source Han Sans SC',sans-serif; font-size: 10.5pt; line-height: 1.6; color:#111; }
h1 { font-size: 16pt; text-align:center; margin: 0 0 8mm; }
h2 { font-size: 13pt; border-left: 4px solid #2f6fb3; padding-left: 6px; margin: 10mm 0 4mm; page-break-before: always; }
h2:first-of-type { page-break-before: avoid; }
h3 { font-size: 11pt; margin: 6mm 0 2mm; page-break-after: avoid; }
blockquote.q { margin: 0 0 3mm; padding: 1mm 0 1mm 4mm; border-left: 2px solid #c8d6e5; color:#333; }
blockquote.q p { margin: 0.4mm 0; }
strong { color:#0b4c8c; }
li { margin-left: 4mm; }
ul { margin: 0 0 2mm 0; }
hr.sep { border: 0; border-top: 1px solid #ddd; margin: 5mm 0; }
"""

DST.write_text(
    "<!doctype html><html><head><meta charset='utf-8'><title>传染病学教师重点版题库</title>"
    f"<style>{CSS}</style></head><body>" + "\n".join(out) + "</body></html>",
    encoding="utf-8",
)
print("html ->", DST, len(out), "blocks")
