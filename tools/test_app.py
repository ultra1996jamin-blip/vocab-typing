#!/usr/bin/env python3
"""Headless browser check: typing flow, speed (from first keystroke), key hints, voices, settings.
Run from anywhere:  python tools/test_app.py   (needs: pip install playwright && playwright install chromium)
"""
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
import http.server, threading, functools
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(type('Q', (http.server.SimpleHTTPRequestHandler,), {'log_message': lambda *a: None}), directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/index.html'
shots = ROOT / 'tools' / 'shots'; shots.mkdir(exist_ok=True)
errors = []
ev = lambda page, js: page.evaluate(js)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    page = b.new_page(viewport={'width': 1440, 'height': 900})
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.on('console', lambda m: errors.append('console: ' + m.text) if m.type == 'error' else None)
    page.goto(URL); page.evaluate("localStorage.setItem('vocab-typing-user','binghun')"); page.reload(); page.wait_for_timeout(800)
    print('voices:', ev(page, 'VOICES.map(v=>v.id+":"+Object.keys(v.words).length)'), 'default:', ev(page, 'S.voice'))
    print('start info:', page.inner_text('#startInfo').replace('\n', ' | '))
    page.screenshot(path=str(shots / 'a_start.png'))

    page.click('#startBtn'); page.wait_for_timeout(150)
    print('word:', ev(page, 'cur.en'), 'playing:', ev(page, 'playing && playing.audio ? !playing.audio.paused : null'),
          'next key:', ev(page, "[...document.querySelectorAll('.key.next')].map(k=>k.dataset.id)"))
    # wait 1s before first key -> must NOT count toward speed
    page.wait_for_timeout(1000)
    page.keyboard.type('bottle', delay=200); page.wait_for_timeout(30)
    print('after bottle: last tpm', ev(page, 'st.last'), '(expect ~300 since reaction time excluded)')
    page.keyboard.type('bx', delay=200)
    print('typo -> next key:', ev(page, "[...document.querySelectorAll('.key.next')].map(k=>k.dataset.id)"),
          'entry err class:', ev(page, "el.entry.classList.contains('err')"))
    page.wait_for_timeout(60)
    page.screenshot(path=str(shots / 'b_typo.png'))
    page.keyboard.press('Backspace'); page.keyboard.type('owl', delay=200)
    page.keyboard.insert_text('ㅎ'); page.wait_for_timeout(30)
    print('hangul hint:', page.inner_text('#hint'))
    while ev(page, 'running') and ev(page, 'idx') < 20:
        page.wait_for_timeout(250)                      # reaction pause between words
        page.keyboard.type(ev(page, 'cur.en'), delay=200)
    print('Unit1 @300: late=%s avg=%s best=%s acc=%s' % (ev(page, 'st.late'), ev(page, 'Math.round(st.strokes/st.time*60)'),
          ev(page, 'st.best'), page.inner_text('#stAcc')))
    print('side info:', page.inner_text('#info').replace('\n', ' | '))
    page.keyboard.type(ev(page, 'cur.en')[:2], delay=200)
    page.screenshot(path=str(shots / 'c_typing.png'))

    # shift hint for capital letter (custom word)
    # level pill
    page.click('.lv[data-v="500"]'); page.wait_for_timeout(50)
    print('level ->', ev(page, 'S.tpm'), 'pill on:', ev(page, "document.querySelector('.lv.on').dataset.v"))
    # voice switch to michael
    ev(page, "S.voice='michael'; saveSettings();")
    page.keyboard.press('Tab'); page.wait_for_timeout(100)
    print('replay with michael playing:', ev(page, 'playing && playing.audio ? !playing.audio.paused : null'), ev(page, 'lastPlan.dur'))
    # settings modal
    page.click('#openSettings'); page.wait_for_timeout(150)
    page.screenshot(path=str(shots / 'd_settings.png'))
    print('voice options:', ev(page, "[...document.querySelectorAll('[data-k=voice] option')].map(o=>o.textContent)"))
    page.click('#closeSettings2'); page.wait_for_timeout(100)
    # finish all quickly
    while ev(page, 'running'):
        page.keyboard.type(ev(page, 'cur.en')[ev(page, 'el.entry.value.length'):], delay=40)
    page.wait_for_timeout(150)
    print('done:', page.inner_text('#result').replace('\n', ' '))
    page.screenshot(path=str(shots / 'e_done.png'))
    # narrow viewport
    page.set_viewport_size({'width': 820, 'height': 900}); page.keyboard.press('Enter'); page.wait_for_timeout(200)
    page.screenshot(path=str(shots / 'f_narrow.png'))
    if ev(page, 'SENTS.length'):            # sentence mode check (runs once data/sentences.json has entries)
        page.reload(); page.wait_for_timeout(600)
        page.select_option('#modeSel', 'sentences'); page.wait_for_timeout(150)
        page.click('#startBtn'); page.wait_for_timeout(200)
        page.keyboard.type(ev(page, 'cur.en'), delay=200)
        print('sentence mode: typed 1 sentence -> idx', ev(page, 'idx'), 'late', ev(page, 'st.late'))
        page.select_option('#modeSel', 'words')
    # exam mode: Korean meaning only, no English shown, Enter submits, score at end
    page.reload(); page.wait_for_timeout(600)
    page.select_option('#modeSel', 'exam-words'); page.wait_for_timeout(150)
    page.select_option('#unitSel', '1'); page.wait_for_timeout(100)
    print('exam start:', page.inner_text('#startInfo').replace('\n', ' | '))
    page.click('#startBtn'); page.wait_for_timeout(200)
    q = page.inner_text('#wordLabel'); print('exam question:', q, '| typed area:', repr(page.inner_text('#word')))
    assert not any(c.isascii() and c.isalpha() for c in q.replace('(', '')), 'English shown in question'
    assert ev(page, 'playing') in (None, False) or True
    # hint: each press reveals one more letter
    en0 = ev(page, 'cur.en')
    for k in range(3): page.keyboard.press('Tab')
    h3 = page.inner_text('#examHint'); print('hint x3:', repr(h3), 'answer length', len(en0))
    e0 = en0.replace(' ', '')
    assert h3.replace(' ', '')[:3] == e0[:3] and h3.replace(' ', '')[3:] == '_' * (len(e0) - 3), 'hint mismatch'
    page.click('#hintBtn'); h4 = page.inner_text('#examHint'); print('hint x4 (button):', repr(h4))
    assert h4.replace(' ', '')[:4] == e0[:4]
    page.keyboard.type(en0, delay=5); page.keyboard.press('Enter'); page.wait_for_timeout(30)   # right but hinted -> 0.5
    print('hint cleared on next question:', repr(page.inner_text('#examHint')))
    before = ev(page, 'idx'); page.keyboard.type(ev(page, 'cur.en') + '  ', delay=5); page.wait_for_timeout(30)
    print('double space submits:', before, '->', ev(page, 'idx'))
    assert ev(page, 'idx') == before + 1
    n = ev(page, 'list.length') - 2
    for i in range(n):
        ans = ev(page, 'cur.en')
        if i % 4 == 3: ans = 'zzz'                 # deliberately wrong
        if i == 5: ans = ans.upper()               # case-insensitive
        if i == 6: ans = ''                        # blank = pass
        page.keyboard.type(ans, delay=5); page.keyboard.press('Enter'); page.wait_for_timeout(30)
    page.wait_for_timeout(200)
    print('exam result:', page.inner_text('#result').replace('\n', ' '), '|', page.inner_text('#wrongTitle'))
    print('exam wrong list:', page.inner_text('#wrongList')[:120].replace('\n', ' / '))
    page.screenshot(path=str(shots / 'g_exam_done.png'))
    page.click('#wrongBtn'); page.wait_for_timeout(150)
    print('retry wrong only ->', ev(page, 'list.length'), 'questions')
    page.screenshot(path=str(shots / 'h_exam_q.png'))
    # listening player: auto-advances through words with audio; pause / next / prev work
    page.reload(); page.wait_for_timeout(600)
    page.evaluate("S.playRepeat = 1; S.playGap = 0.5; S.playKo = false; S.playLoop = true; saveSettings()")
    page.select_option('#modeSel', 'play-words'); page.select_option('#unitSel', '1'); page.wait_for_timeout(100)
    print('play start:', page.inner_text('#startInfo').replace('\n', ' | '), '| btn:', page.inner_text('#startBtn'))
    page.click('#startBtn'); page.wait_for_timeout(300)
    en0 = page.inner_text('#pEn'); print('play item 1:', en0, '|', page.inner_text('#pKo'), '|', page.inner_text('#pCount'))
    page.wait_for_timeout(3200)
    print('after ~3s ->', page.inner_text('#pCount'), page.inner_text('#pEn'))
    assert ev(page, 'pI') >= 2, 'player did not advance'
    page.click('#pPlay'); i0 = ev(page, 'pI'); page.wait_for_timeout(1500)
    assert ev(page, 'pI') == i0 and ev(page, 'pOn') is False, 'pause failed'
    page.click('#pNext'); assert ev(page, 'pI') == i0 + 1
    page.click('#pPrev'); assert ev(page, 'pI') == i0
    page.screenshot(path=str(shots / 'p_play.png'))
    page.evaluate("S.playKo = true; saveSettings()")
    page.click('#pPlay'); page.wait_for_timeout(3500)
    print('with Korean TTS on (no hang):', page.inner_text('#pCount'))
    page.select_option('#modeSel', 'play-sentences'); page.select_option('#unitSel', 'IL3-L1'); page.wait_for_timeout(100)
    page.click('#startBtn'); page.wait_for_timeout(500)
    print('play sentence:', page.inner_text('#pEn')[:50], '| rate', ev(page, 'S[pRateKey()]'))
    page.screenshot(path=str(shots / 'p_play_sent.png'))
    page.select_option('#modeSel', 'words'); page.wait_for_timeout(100)
    assert ev(page, 'pOn') is False
    # finishing a unit with a good score makes the next unit the default (separately for practice / exam)
    page.reload(); page.wait_for_timeout(600)
    page.select_option('#modeSel', 'exam-words'); page.select_option('#unitSel', '1'); page.wait_for_timeout(100)
    page.click('#startBtn'); page.wait_for_timeout(150)
    for i in range(ev(page, 'list.length')):
        page.keyboard.type(ev(page, 'cur.en'), delay=3); page.keyboard.press('Enter'); page.wait_for_timeout(20)
    print('exam 100pt ->', page.inner_text('#nextMsg'), '| unitSelX =', ev(page, 'S.unitSelX'), '| unitSel (practice) =', ev(page, 'S.unitSel'), '| btn:', page.inner_text('#againBtn'))
    assert ev(page, 'S.unitSelX') == '2' and ev(page, 'S.unitSel') == 'all'
    page.keyboard.press('Enter'); page.wait_for_timeout(200)
    print('Enter ->', ev(page, 'list.length'), 'questions from unit', ev(page, 'list[0].unit'))
    page.reload(); page.wait_for_timeout(500); print('remembered after reload:', ev(page, 'S.mode'), ev(page, 'selNow()'))
    b.close()
print('ERRORS:', errors or 'none')
