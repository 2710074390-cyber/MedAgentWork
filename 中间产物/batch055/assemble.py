# -*- coding: utf-8 -*-
"""装配 TKC 主复习资料：科目层 + M01–M12 分片 + 附录。

用法：python 中间产物/batch055/assemble.py [--dry]
输出：复习资料/外科学教师重点版/外科学（二）教师重点版_TKC_主复习资料.md
      Obsidian产物/教师重点浓缩版/外科学（二）_教师重点浓缩版_主复习资料.md
"""
import re
import sys
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRAG = ROOT / '中间产物' / 'batch055' / 'review_frag'
MODS = [f'M{i:02d}' for i in range(1, 13)]
OUT_ENG = ROOT / '复习资料' / '外科学教师重点版' / '外科学（二）教师重点版_TKC_主复习资料.md'
OUT_OBS = ROOT / 'Obsidian产物' / '教师重点浓缩版' / '外科学（二）_教师重点浓缩版_主复习资料.md'
APPENDIX = FRAG / 'M99_附录.md'


def read(p: Path) -> str:
    return p.read_text(encoding='utf-8').strip()


def main() -> int:
    missing = [m for m in MODS if not (FRAG / f'{m}.md').exists()]
    if missing:
        print(f'缺少分片: {missing}')
        return 2
    head = read(FRAG / 'M00_科目层.md')
    parts = []
    blocks = {}
    for m in MODS:
        t = read(FRAG / f'{m}.md')
        blocks[m] = len(re.findall(r'^#### ', t, flags=re.M))
        if not re.search(r'^## 模块', t, flags=re.M):
            print(f'{m}: 缺 ## 模块 标题')
        parts.append(t)
    # 回填模块速览地图的考点块数量
    def repl(mo: re.Match) -> str:
        key = mo.group(1)
        return f'| {key} |' if False else mo.group(0).replace(f'§{key}', str(blocks[key]))
    head = re.sub(r'§(M\d\d)', repl, head)
    app = read(APPENDIX) if APPENDIX.exists() else ''
    doc = head + '\n\n---\n\n' + '\n\n---\n\n'.join(parts)
    if app:
        doc += '\n\n---\n\n' + app
    doc = doc.rstrip() + '\n'
    # 统计
    chars = len(doc)
    pages = chars / 1000
    kps = re.findall(r'📌 重点原文（第(\d+)条）', doc)
    uniq = sorted({int(x) for x in kps})
    print(f'字符数 {chars}  约 {pages:.0f} 面  分片块数 {blocks}')
    print(f'📌 落点 {len(kps)} 行，唯一条号 {len(uniq)}/118')
    miss = [i for i in range(1, 119) if i not in uniq]
    if miss:
        print(f'缺条号: {miss}')
    dup = [i for i in range(1, 119) if kps.count(str(i)) > 2]
    if dup:
        print(f'重复锚点(>2次): {dup}')
    bad = re.findall(r'\*\*|mermaid|<details>', doc)
    if bad:
        print(f'禁用标记: {set(bad)} x{len(bad)}')
    if '--dry' in sys.argv:
        return 0 if not miss else 1
    OUT_ENG.parent.mkdir(parents=True, exist_ok=True)
    OUT_OBS.parent.mkdir(parents=True, exist_ok=True)
    OUT_ENG.write_text(doc, encoding='utf-8')
    shutil.copyfile(OUT_ENG, OUT_OBS)
    print(f'写出 {OUT_ENG}')
    print(f'写出 {OUT_OBS}')
    return 0 if not miss else 1


if __name__ == '__main__':
    raise SystemExit(main())