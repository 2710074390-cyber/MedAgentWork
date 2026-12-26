import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
src, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=False, args=["--no-sandbox"])
    page = browser.new_page()
    page.goto(src.as_uri(), wait_until="networkidle")
    page.emulate_media(media="print")
    page.pdf(path=str(out), format="A4", print_background=True,
             margin={"top":"12mm","bottom":"12mm","left":"10mm","right":"10mm"})
    browser.close()
print("PDF:", out, out.stat().st_size)
