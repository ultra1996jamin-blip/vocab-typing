"""users: picker on first visit, per-user unit lists + separate settings, old-unit grouping"""
import subprocess, time
from playwright.sync_api import sync_playwright
srv = subprocess.Popen(["python3", "-m", "http.server", "8766"], cwd=__file__.rsplit("/tools", 1)[0], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
err = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(); pg.on("pageerror", lambda e: err.append(str(e)))
        pg.goto("http://localhost:8766/index.html"); pg.wait_for_timeout(1500)
        print("picker shown first visit:", pg.is_visible("#userOv"))
        pg.click("button[data-u=dad]"); pg.wait_for_timeout(1500)
        print("dad:", pg.inner_text("#userBtn"), "units:", pg.eval_on_selector_all("#unitSel option", "o=>o.map(x=>x.textContent)"))
        pg.click("#userBtn"); pg.click("button[data-u=binghun]"); pg.wait_for_timeout(1500)
        opts = pg.eval_on_selector_all("#unitSel option", "o=>o.map(x=>x.textContent)")
        print("binghun:", pg.inner_text("#userBtn"), len(opts), "options; old group:", pg.eval_on_selector_all("#unitSel optgroup", "g=>g.map(x=>x.label)"))
        pg.reload(); pg.wait_for_timeout(1000); print("remembered:", pg.inner_text("#userBtn"), "picker hidden:", not pg.is_visible("#userOv"))
        b.close()
finally:
    srv.terminate()
print("ERRORS:", err or "none")
