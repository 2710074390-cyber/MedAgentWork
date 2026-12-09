"""站点刷题入口的门禁（2026-12-10）。

背景：/drill 在 2026-12-06 被改成跳「本站自托管副本」/drill-app/，那份副本是纯静态
快照——同源没有 /api/*，Cloudflare Pages 对 POST 直接回 405（空 body），于是
所有人在网页版都登录不上（前端只能报「登录失败 HTTP 405」），题库也停在 17 库 3045 题。
2026-12-10 回切源站。

这个测试只钉三件「改错就会静默坏掉」的事：
1. `/drill` 必须跳到**带后端**的源站（https + sharecode），不能跳站内相对路径；
2. `/drill-app/` 如果还在，必须是跳板页且指向同一个 ENTRY（不能又变回静态副本）；
3. 本站 sw.js 必须放行 /drill 导航，否则 SW 跟随 302 会把 URL 留在本站、/api/* 全打回本站。

纯文本断言，不依赖任何服务；在 CI 的 `pytest tests/` 里跑。
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRILL_FN = ROOT / "functions" / "drill" / "[[path]].js"
STUB = ROOT / "drill-app" / "index.html"
SW = ROOT / "sw.js"


def _entry() -> str:
    assert DRILL_FN.exists(), f"缺少 {DRILL_FN}"
    text = DRILL_FN.read_text(encoding="utf-8")
    m = re.search(r'const\s+ENTRY\s*=\s*"([^"]+)"', text)
    assert m, "functions/drill 里找不到 ENTRY 常量"
    return m.group(1)


def test_drill_redirects_to_backend_origin() -> None:
    """入口必须跳源站（有 /api 后端），不能跳站内静态副本。"""
    entry = _entry()
    assert entry.startswith("https://"), f"ENTRY 必须是 https 绝对地址，实际 {entry!r}"
    assert "sharecode=" in entry, f"ENTRY 缺少 sharecode（会 403「链接不完整」）：{entry}"
    assert ".pages.dev" not in entry, f"ENTRY 指向本站自身，会绕回静态副本：{entry}"


def test_drill_location_uses_entry() -> None:
    """location 必须是 ENTRY，不能悄悄改回 DEST 之类的站内路径。"""
    text = DRILL_FN.read_text(encoding="utf-8")
    assert re.search(r"location:\s*ENTRY", text), \
        "functions/drill 的 location 不再是 ENTRY（是否又被改成站内副本 /drill-app/？）"


def test_drill_app_stub_points_to_same_entry() -> None:
    """/drill-app/ 若保留，必须是跳板页；旧静态副本（无后端）不得回魂。"""
    if not STUB.exists():
        return
    html = STUB.read_text(encoding="utf-8")
    entry = _entry()
    assert entry in html, "drill-app/index.html 不是跳板页：没有指向 ENTRY"
    assert "http-equiv=\"refresh\"" in html, "跳板页缺少 meta refresh（脚本被拦就跳不动）"
    assert "<form" not in html.lower(), "跳板页不该有表单：这份副本没有后端"


def test_service_worker_lets_drill_navigate() -> None:
    """SW 必须放行 /drill 导航：跟随 302 会留下错误 URL（2026-10-20 事故）。"""
    assert SW.exists(), "缺少 sw.js"
    js = SW.read_text(encoding="utf-8")
    assert re.search(r"u\.pathname\s*===\s*'/drill'", js), "sw.js 没有放行 /drill 导航"
