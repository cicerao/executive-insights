"""Refresh the README screenshots: python tools/screenshots.py (needs playwright and chromium)."""
import subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "img"
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8767", "-d", str(ROOT / "site")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
base = "http://localhost:8767/"
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 1000}, device_scale_factor=1.5)
        def go(url):
            pg.goto(base + url); pg.wait_for_timeout(1200)
        def sections(name, first, last):
            boxes = [pg.locator("section.block").nth(i).bounding_box() for i in (first, last)]
            top, bottom = boxes[0]["y"], boxes[1]["y"] + boxes[1]["height"]
            pg.screenshot(path=OUT / name, full_page=True, clip={"x": 40, "y": top - 10, "width": 1200, "height": bottom - top + 20})
        go("index.html"); pg.screenshot(path=OUT / "summary.png", full_page=True, clip={"x": 0, "y": 0, "width": 1280, "height": 960})
        go("brief.html"); sections("brief.png", 0, 2)
        go("weekly.html"); sections("what-changed.png", 1, 2)
        go("drivers.html"); sections("drivers-learned.png", 1, 1); sections("drivers-what-if.png", 5, 5)
        go("operations.html?site=River%20Bend&metric=availability&weeks=13"); sections("operations-map.png", 2, 2)
        go("maintenance.html"); sections("maintenance.png", 2, 2)
        go("weekly.html"); pg.click("#about"); pg.wait_for_timeout(400); pg.screenshot(path=OUT / "about-this-panel.png")
        pg.keyboard.press("Escape"); pg.keyboard.press("Control+k"); pg.keyboard.type("river"); pg.wait_for_timeout(300)
        pg.screenshot(path=OUT / "search.png", clip={"x": 300, "y": 80, "width": 680, "height": 560})
        m = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        m.goto(base + "index.html"); m.wait_for_timeout(1200); m.screenshot(path=OUT / "phone.png")
        b.close()
finally:
    srv.terminate()
print(sorted(x.name for x in OUT.glob("*.png")))
