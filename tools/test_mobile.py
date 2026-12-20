#!/usr/bin/env python3
"""Mobile (Android Chrome-like) check: touch + IME composition typing in practice and exam mode.
English words typed through an IME *composition* (what Gboard does) must be accepted, not rejected as Hangul."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import http.server, threading, functools

ROOT = Path(__file__).resolve().parent.parent
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(type('Q', (http.server.SimpleHTTPRequestHandler,), {'log_message': lambda *a: None}), directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/index.html'
shots = ROOT / 'tools' / 'shots'; shots.mkdir(exist_ok=True)
errs = []

def ime_type(cdp, text, finish=True):
    """Type text the way an Android soft keyboard does: growing composition, then commit."""
    for i in range(1, len(text) + 1):
        cdp.send('Input.imeSetComposition', {'text': text[:i], 'selectionStart': i, 'selectionEnd': i})
    if finish:
        cdp.send('Input.insertText', {'text': text})

with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    ctx = b.new_context(**pw.devices['Pixel 7'])
    page = ctx.new_page()
    page.on('pageerror', lambda e: errs.append(str(e)))
    cdp = ctx.new_cdp_session(page)
    page.goto(URL); page.evaluate("localStorage.setItem('vocab-typing-user','binghun')"); page.reload(); page.wait_for_timeout(800)
    ev = lambda js: page.evaluate(js)

    # --- practice: composing English must advance words ---
    page.select_option('#unitSel', '1'); page.tap('#startBtn'); page.wait_for_timeout(250)
    ok = 0
    for i in range(3):
        w = ev('cur.en'); idx = ev('idx')
        ime_type(cdp, w, finish=False)             # composition still open, like a predictive keyboard
        page.wait_for_timeout(60)
        if ev('idx') == idx + 1: ok += 1
        else: print('  word did not advance:', w, '| hint:', page.inner_text('#hint'))
    print('practice (composing) advanced', ok, '/ 3 words')
    assert ok == 3
    page.screenshot(path=str(shots / 'm1_practice.png'))

    # --- exam: composition + Enter, and Android ". " (double-space) submit ---
    page.reload(); page.wait_for_timeout(500)
    page.select_option('#modeSel', 'exam-words'); page.select_option('#unitSel', '1'); page.tap('#startBtn'); page.wait_for_timeout(200)
    w = ev('cur.en'); ime_type(cdp, w)
    page.keyboard.press('Enter'); page.wait_for_timeout(60)
    print('exam Enter during composition -> idx', ev('idx'), 'correct', ev('st.correct'))
    assert ev('idx') == 1 and ev('st.correct') == 1
    w = ev('cur.en'); ime_type(cdp, w)
    cdp.send('Input.insertText', {'text': '. '})   # Gboard: two spaces -> ". "
    page.wait_for_timeout(60)
    print('exam ". " submit -> idx', ev('idx'), 'correct', ev('st.correct'))
    assert ev('idx') == 2 and ev('st.correct') == 2
    page.screenshot(path=str(shots / 'm2_exam.png'))

    # --- sentences: slow target typing speed, speech not sped up ---
    page.select_option('#modeSel', 'sentences'); page.select_option('#unitSel', 'IL3-L1'); page.wait_for_timeout(100)
    print('sentence tpm', ev('tpmNow()'), 'levels', ev('levelsNow().join(",")'))
    page.tap('#startBtn'); page.wait_for_timeout(300)
    print('sentence plan rate', round(ev('lastPlan ? lastPlan.rate : -1'), 2))
    page.screenshot(path=str(shots / 'm3_sentence.png'))
    b.close()
print('ERRORS:', errs or 'none')
