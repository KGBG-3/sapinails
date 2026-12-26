"""The booking form from start to finish, against the stand-in booking system (harness.py):
what the page sends with and without the box "no invitations", what the client is told, what happens when the
server does not know the field or is down, and that the box works from the keyboard and passes the axe checker.
Also the strip of days: the sign for free days further left, the shake of a full day, the keyboard and the screen reader.
And the line under the treatments that says that add-ons cost extra.
Run:  python3 tools/tests/check_booking.py   (add a folder name to keep screenshots there)"""
import sys, pathlib, datetime, json, re, zoneinfo
from playwright.sync_api import sync_playwright
from harness import *
SHOTS = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
if SHOTS: SHOTS.mkdir(parents=True, exist_ok=True)
fails = []
def check(name, cond, detail=''):
    print(('  ok   ' if cond else '  FAIL ') + name + (' :: ' + str(detail) if detail and not cond else ''))
    if not cond: fails.append(name)
SIX = {'p_service', 'p_start', 'p_name', 'p_phone', 'p_note', 'p_addons'}
LABEL = 'לא לשלוח לי הזמנות לקבוע תור חדש'
DONE = 'הבקשה שלך נרשמה: לא יישלחו אלייך הזמנות לקבוע תור חדש.'

def to_details(pg, name='נועה בדיקה', phone='050-123-4567', note=''):
    pg.goto(BASE + 'book/'); pg.wait_for_selector('.svc')
    pg.locator('.svc').first.click(); pg.wait_for_selector('.slot')
    pg.locator('.slot').first.click(); pg.wait_for_selector('#stDetails:not([hidden])')
    pg.fill('#fName', name); pg.fill('#fPhone', phone)
    if note: pg.fill('#fNote', note)

def bookings(calls): return [b for n, b in calls if n == 'request_booking']

with server(), sync_playwright() as pw:
    b = pw.chromium.launch()

    def run(label, server='new', status='pending', width=390, tick=False, note='', shot=None):
        ctx = b.new_context(viewport={'width': width, 'height': 844}, device_scale_factor=2 if shot and SHOTS else 1, locale='he-IL', timezone_id='Asia/Jerusalem')
        calls = []; ext = []; mock_backend(ctx, booking_status=status, calls=calls, external=ext, server=server)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
        pg.on('console', lambda m: errs.append(m.text[:160]) if m.type == 'error' and 'status of 404' not in m.text and 'status of 503' not in m.text else None)
        to_details(pg, note=note)
        if tick: pg.locator('#fNoPromo').check()
        if shot and SHOTS: settle(pg); pg.locator('#stDetails').screenshot(path=str(SHOTS / f'{shot}-form.png'))
        pg.click('#send'); pg.wait_for_timeout(900)
        if shot and SHOTS and pg.locator('#result').is_visible(): pg.locator('#result').screenshot(path=str(SHOTS / f'{shot}-result.png'))
        return ctx, pg, calls, errs, ext

    print('1. the box is there, off by default, and reachable')
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem')
    calls = []; mock_backend(ctx, calls=calls)
    pg = ctx.new_page(); to_details(pg)
    box = pg.locator('#fNoPromo')
    check('the box exists and is not ticked', box.count() == 1 and not box.is_checked())
    check('its label is its name', pg.get_by_label(LABEL, exact=False).count() == 1 and pg.get_by_role('checkbox', name=LABEL, exact=False).count() == 1)
    check('the label says the reminders still come', 'אישור ותזכורת לתור הזה יישלחו כרגיל' in pg.locator('label.check', has=box).inner_text())
    order = pg.evaluate("""() => [...document.querySelectorAll('#form input, #form textarea, #form button')].filter(e => e.offsetParent).map(e => e.id || e.dataset.act)""")
    check('order: remember, the box, then the button', order[-3:] == ['fRemember', 'fNoPromo', 'send'], order)
    pg.locator('#fRemember').focus(); pg.keyboard.press('Tab')
    check('Tab moves from "remember" to the box', pg.evaluate('document.activeElement.id') == 'fNoPromo')
    pg.keyboard.press('Space'); check('Space ticks it', box.is_checked())
    ring = pg.evaluate("""() => { const s = getComputedStyle(document.activeElement); return s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2; }""")
    check('the focus ring shows on the box', ring)
    pg.keyboard.press('Space'); check('Space clears it', not box.is_checked())
    pg.locator('label.check', has=box).locator('span').first.click(); check('a tap on the text ticks it', box.is_checked())
    size = box.bounding_box()
    check('the box is big enough to tap (label row at least 24px high)', pg.locator('label.check', has=box).bounding_box()['height'] >= 24 and size['width'] >= 22, size)
    check('the note under the button points at the box', 'אפשר לסמן את זה כאן למעלה' in pg.locator('#form').inner_text())
    for w in (390, 320):
        pg.set_viewport_size({'width': w, 'height': 844}); pg.wait_for_timeout(200)
        res = axe(pg, f'book/ details step @{w}')
        check(f'axe: no violations on the details step @{w}', not res['violations'], [v['id'] for v in res['violations']])
        check(f'nothing wider than the screen @{w}', pg.evaluate('document.documentElement.scrollWidth') <= w, pg.evaluate('document.documentElement.scrollWidth'))
    ctx.close()

    print('2. without the box: the page sends what it always sent')
    ctx, pg, calls, errs, ext = run('plain', shot='1-plain')
    bk = bookings(calls)
    check('one booking call with the six fields only', len(bk) == 1 and set(bk[0]) == SIX, bk and sorted(bk[0]))
    check('the result shows, with no line about invitations', pg.locator('#result').is_visible() and DONE not in pg.locator('#result').inner_text())
    check('no errors, nothing asked from outside', not errs and not ext, (errs, ext))
    ctx.close()

    print('3. with the box: the field travels, and she is told it was taken')
    ctx, pg, calls, errs, ext = run('ticked', tick=True, note='ורוד בבקשה', shot='2-ticked')
    bk = bookings(calls)
    check('one booking call, with p_no_promo: true', len(bk) == 1 and set(bk[0]) == SIX | {'p_no_promo'} and bk[0]['p_no_promo'] is True, bk and sorted(bk[0]))
    check('her note is sent as she wrote it', bk[0]['p_note'] == 'ורוד בבקשה', bk[0]['p_note'])
    check('the result says the request was taken', DONE in pg.locator('#result').inner_text(), pg.locator('#result').inner_text()[-200:])
    check('the heading of the result has the focus', pg.evaluate("document.activeElement === document.querySelector('#result h2')"))
    res = axe(pg, 'book/ result with the line')
    check('axe: no violations on the result', not res['violations'], [v['id'] for v in res['violations']])
    check('no errors', not errs, errs)
    # a second booking in the same visit: the box stays as she left it
    pg.locator('[data-act=again]').click(); pg.wait_for_selector('.svc')
    pg.locator('.svc').first.click(); pg.wait_for_selector('.slot'); pg.locator('.slot').nth(1).click(); pg.wait_for_selector('#stDetails:not([hidden])')
    check('"another booking": the box is still ticked', pg.locator('#fNoPromo').is_checked())
    ctx.close()

    print('4. with the box, confirmed at once (a returning client)')
    ctx, pg, calls, errs, ext = run('ticked-confirmed', status='confirmed', tick=True, shot='3-confirmed')
    check('the confirmed result also says the request was taken', 'התור נקבע' in pg.locator('#result').inner_text() and DONE in pg.locator('#result').inner_text())
    ctx.close()

    print('5. a server that does not know the field (after an undo of the database change)')
    ctx, pg, calls, errs, ext = run('old-server', server='old', tick=True, note='ורוד בבקשה')
    bk = bookings(calls)
    check('first the new call, then the six fields again', len(bk) == 2 and 'p_no_promo' in bk[0] and set(bk[1]) == SIX, [sorted(x) for x in bk])
    check('the request reaches Sapir in the note, before the client\'s own words', len(bk) == 2 and bk[1]['p_note'] == 'ביקשה לא לקבל הזמנות לקבוע תור. ורוד בבקשה', bk and bk[-1]['p_note'])
    check('the booking is saved and she is told', pg.locator('#result').is_visible() and DONE in pg.locator('#result').inner_text())
    ctx.close()
    ctx, pg, calls, errs, ext = run('old-server-long-note', server='old', tick=True, note='א' * 300)
    bk = bookings(calls)
    check('a full-length note is cut to 300 and still starts with the request', len(bk) == 2 and len(bk[1]['p_note']) == 300 and bk[1]['p_note'].startswith('ביקשה לא לקבל הזמנות'), bk and len(bk[-1]['p_note']))
    ctx.close()
    ctx, pg, calls, errs, ext = run('old-server-plain', server='old')
    check('without the box an old server gets one plain call', len(bookings(calls)) == 1 and set(bookings(calls)[0]) == SIX and pg.locator('#result').is_visible())
    ctx.close()

    print('6. the server is down')
    ctx, pg, calls, errs, ext = run('down', server='down', tick=True)
    check('one call only, no second try without the field', len(bookings(calls)) == 1, len(bookings(calls)))
    check('she sees the connection message and can try again', pg.locator('#sendErr').is_visible() and 'אין חיבור' in pg.locator('#sendErr').inner_text() and pg.locator('#send').is_enabled() and not pg.locator('#result').is_visible())
    check('the box is still ticked for the next try', pg.locator('#fNoPromo').is_checked())
    ctx.close()

    print('7. the box in the accessibility modes')
    for mode, w in (('text-130', 390), ('text-130', 320), ('contrast', 390), ('font', 390)):
        ctx = b.new_context(viewport={'width': w, 'height': 844}, device_scale_factor=2 if SHOTS else 1, locale='he-IL', timezone_id='Asia/Jerusalem')
        mock_backend(ctx)
        ctx.add_init_script("try { localStorage.setItem('sapinails.ax', JSON.stringify(%s)); localStorage.setItem('sapinails.notice', '1'); } catch (e) {}" % {
            'text-130': '{"size":2}', 'contrast': '{"contrast":true}', 'font': '{"font":true}'}[mode])
        pg = ctx.new_page(); to_details(pg); pg.locator('#fNoPromo').check(); settle(pg)
        applied = pg.evaluate("(document.documentElement.className + ' ' + (document.documentElement.getAttribute('data-ax-size') ? 'size-' + document.documentElement.getAttribute('data-ax-size') : '')).trim()")
        lab = pg.locator('label.check', has=pg.locator('#fNoPromo')).bounding_box()
        sw = pg.evaluate('document.documentElement.scrollWidth')
        check(f'{mode} @{w}: applied ({applied.strip() or "no class"}), label inside the screen, no sideways scroll', bool(applied.strip()) and lab['x'] >= 0 and lab['x'] + lab['width'] <= w + 1 and sw <= w, (applied, lab, sw))
        res = axe(pg, f'book/ details {mode} @{w}')
        check(f'{mode} @{w}: axe', not res['violations'], [v['id'] for v in res['violations']])
        if SHOTS: pg.locator('#stDetails').screenshot(path=str(SHOTS / f'4-{mode}-{w}.png'))
        ctx.close()

    print('8. the strip of days: what is further left has a sign, and a full day shakes its head')
    IL = zoneinfo.ZoneInfo('Asia/Jerusalem')
    midnight = datetime.datetime.now(IL).replace(hour=0, minute=0, second=0, microsecond=0)
    day = lambda i: (midnight + datetime.timedelta(days=i)).date()
    at = lambda i: datetime.datetime.combine(day(i), datetime.time(), IL)
    works = [i for i in range(1, 31) if INFO['settings']['hours'][str((day(i).weekday() + 1) % 7)]]
    # a calendar like the days after a holiday: one free day, nothing for the rest of that week, then every second working day
    first = next(i for i in works if i >= 4)
    free = [first] + [i for i in works if i > first + 5][::2]
    taken = lambda keep: [(at(i), at(i + 1)) for i in range(0, 32) if i not in keep]
    STRIP = """() => {
        const strip = document.querySelector('#days'), more = document.querySelector('#moreDays'), s = strip.getBoundingClientRect(), m = more.getBoundingClientRect();
        const left = more.hidden ? s.left : m.right;
        const days = [...strip.querySelectorAll('.day')].map(d => { const r = d.getBoundingClientRect(); return { k: d.dataset.k, free: !d.classList.contains('off'), on: d.getAttribute('aria-pressed') === 'true', whole: r.left >= left - 1 && r.right <= s.right + 1, cut: r.left < left - 1 && r.right > left + 1, right: Math.round(s.right - r.right), l: r.left }; });
        const box = document.querySelector('.slots').getBoundingClientRect(), out = [...document.querySelectorAll('.slot')].filter(e => { const r = e.getBoundingClientRect(); return r.left < box.left - 1 || r.right > box.right + 1; }).length;
        return { days, out, sign: more.hidden ? null : more.querySelector('b').innerText.replace(/\s+/g, ' ').trim(), wide: document.documentElement.scrollWidth - innerWidth };
    }"""
    def strip(pg):
        s = pg.evaluate(STRIP); s['whole'] = [d['k'] for d in s['days'] if d['whole']]
        s['hidden'] = [d['k'] for d in s['days'] if d['free'] and not d['whole'] and d['l'] < pg.viewport_size['width'] / 2]
        return s
    def tap(pg, sel):   # like a finger: Playwright's own click refuses a button that is marked as unavailable
        r = pg.locator(sel).bounding_box(); pg.touchscreen.tap(r['x'] + r['width'] / 2, r['y'] + r['height'] / 2)
    def swipe(pg, sel, dx):   # a finger that lands on sel and moves dx pixels
        r = pg.locator(sel).bounding_box(); x, y = r['x'] + r['width'] / 2, r['y'] + r['height'] / 2; cdp = pg.context.new_cdp_session(pg)
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
        for i in range(1, 15): cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x + dx * i / 14, 'y': y}]}); pg.wait_for_timeout(16)
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); pg.wait_for_timeout(1300)
    def open_strip(w=390, keep=free, ax=None, **kw):
        ctx = b.new_context(viewport={'width': w, 'height': 844}, device_scale_factor=2 if SHOTS else 1, locale='he-IL', timezone_id='Asia/Tokyo', has_touch=True, **kw)
        mock_backend(ctx, busy=taken(keep))
        ctx.add_init_script("try { localStorage.setItem('sapinails.notice', '1'); %s } catch (e) {}" % (f"localStorage.setItem('sapinails.ax', JSON.stringify({json.dumps(ax)}));" if ax else ''))
        pg = ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)))
        pg.goto(BASE + 'book/'); pg.wait_for_selector('.svc'); pg.locator('.svc').first.click(); pg.wait_for_selector('#timeBody :is(.slot, .empty-day)'); pg.wait_for_timeout(500)
        return ctx, pg
    key = lambda i: day(i).isoformat()
    for w, ax in [(w, None) for w in (320, 360, 375, 390, 402, 412, 430, 440, 768)] + [(390, {'size': 1}), (390, {'size': 2}), (320, {'size': 2}), (390, {'contrast': True})]:
        ctx, pg = open_strip(w, ax=ax); s = strip(pg); tag = f'@{w}{" " + json.dumps(ax) if ax else ""}'
        on = next(d for d in s['days'] if d['on'])
        check(f'{tag}: opens on the first free day, whole, with the later days beside it', on['k'] == key(first) and s['whole'][0] == key(first), (on, s['whole']))
        n = len(s['hidden'])
        check(f'{tag}: there are free days that are not in view ({n}), and the sign says so', n > 1 and s['sign'] == 'עוד ימים פנויים' and pg.get_by_role('button', name=re.compile(r'^עוד ימים פנויים ?, מעבר ליום הפנוי הבא$')).count() == 1, (s['sign'], s['hidden']))
        check(f'{tag}: the words of the sign fit in it', pg.evaluate("() => { const m = document.querySelector('#moreDays>span').getBoundingClientRect(), b = document.querySelector('#moreDays b').getBoundingClientRect(); return b.left >= m.left + 2 && b.right <= m.right - 2 && b.bottom <= m.bottom - 2; }"))
        check(f'{tag}: no day is cut in half beside the sign, and the page does not scroll sideways', not any(d['cut'] for d in s['days']) and s['wide'] <= 0, [d for d in s['days'] if d['cut']])
        check(f'{tag}: the hours stay inside their box', s['out'] == 0, s['out'])
        if SHOTS: pg.locator('#stTime').screenshot(path=str(SHOTS / f'8-days-{w}{"-" + "-".join(ax) if ax else ""}.png'))
        seen = set(s['whole']); taps = 0
        while strip(pg)['sign'] and taps < 30:
            nxt = strip(pg)['hidden'][0]; tap(pg, '#moreDays'); taps += 1; pg.wait_for_timeout(700); s = strip(pg); seen |= set(s['whole'])
            if nxt not in s['whole']: check(f'{tag}: a tap on the sign brings the next free day', False, (nxt, s['whole'])); break
        check(f'{tag}: tap after tap, every free day comes into view, and then the sign goes away', {key(i) for i in free} <= seen and strip(pg)['sign'] is None, (taps, sorted({key(i) for i in free} - seen)))
        check(f'{tag}: the taps on the sign did not choose or shake the day under it', next(d for d in s['days'] if d['on'])['k'] == key(first) and pg.locator('.day.no').count() == 0)
        check(f'{tag}: no errors', not pg.errs, pg.errs)
        ctx.close()
    for start, what in (('#moreDays', 'the sign'), (f'.day[data-k="{key(first)}"]', 'a day')):
        ctx, pg = open_strip(430); n = len(strip(pg)['hidden']); swipe(pg, start, 170); s = strip(pg)
        check(f'a swipe that starts on {what} moves the days, stops on whole days, and chooses nothing', s['whole'][0] > key(first) and not any(d['cut'] for d in s['days']) and s['days'][next(i for i, d in enumerate(s['days']) if d['k'] == s['whole'][0])]['right'] in (15, 16, 17) and next(d for d in s['days'] if d['on'])['k'] == key(first), (s['whole'], n, len(s['hidden'])))
        ctx.close()

    ctx, pg = open_strip()
    full = f'.day[data-k="{key(first + 1)}"]'
    hours = pg.locator('.slots').inner_text(); before = pg.evaluate("document.querySelector('#days').scrollLeft")
    tap(pg, full)
    moves = pg.evaluate("""async (sel) => { const out = []; for (let i = 0; i < 40; i++) { out.push(new DOMMatrix(getComputedStyle(document.querySelector(sel)).transform).m41); await new Promise(requestAnimationFrame); } return out; }""", full)
    names = pg.evaluate("sel => [...document.querySelectorAll('.day')].map(e => e.textContent.replace(/\\s+/g, ' ').trim()).slice(0, 3)", full)
    d1 = day(first + 1); months = 'ינואר פברואר מרץ אפריל מאי יוני יולי אוגוסט ספטמבר אוקטובר נובמבר דצמבר'.split(); letters = 'ב׳ ג׳ ד׳ ה׳ ו׳ ש׳ א׳'.split()
    check('the name of a full day says the day, the month and that it is full', pg.get_by_role('button', name=f'יום {letters[d1.weekday()]} {d1.day} ב{months[d1.month - 1]}, אין שעות פנויות', exact=True).count() == 1, names)
    check('a tap on a full day shakes it to both sides', min(moves) < -3 and max(moves) > 3, (min(moves), max(moves)))
    pg.wait_for_timeout(900)
    check('the shake ends and the day is as it was', 'no' not in pg.locator(full).get_attribute('class').split() and pg.locator(full).evaluate("e => getComputedStyle(e).transform") == 'none')
    check('the chosen day, its hours and the place of the strip did not change', pg.locator('.day[aria-pressed=true]').get_attribute('data-k') == key(first) and pg.locator('.slots').inner_text() == hours and abs(pg.evaluate("document.querySelector('#days').scrollLeft") - before) < 2)
    check('a screen reader hears that the day is full', pg.locator('#dayNote').inner_text().endswith(': אין שעות פנויות') and pg.locator('#dayNote').get_attribute('role') == 'status', pg.locator('#dayNote').inner_text())
    tap(pg, full); pg.wait_for_timeout(60); tap(pg, full); pg.wait_for_timeout(60)
    check('a second tap shakes again', pg.evaluate("document.getAnimations().some(a => a.animationName === 'shake-no' && a.playState === 'running' && a.currentTime < 200)"))
    ctx.close()
    for how, kw in (('the accessibility menu', {'ax': {'still': True}}), ("the phone's own setting", {'reduced_motion': 'reduce'})):
        ctx, pg = open_strip(**kw); tap(pg, full); pg.wait_for_timeout(60)
        still = pg.evaluate("sel => { const s = getComputedStyle(document.querySelector(sel)); return [s.transform, s.animationName, s.borderTopColor, s.opacity]; }", full)
        check(f'animations stopped by {how}: nothing moves, and the day still turns red', still == ['none', 'none', 'rgb(179, 38, 30)', '1'], still)
        check(f'animations stopped by {how}: the arrow of the sign is still', pg.evaluate("getComputedStyle(document.querySelector('#moreDays svg')).animationName") == 'none')
        ctx.close()

    ctx, pg = open_strip()
    tap(pg, '#moreDays'); pg.wait_for_timeout(700); s = strip(pg)
    pick = [d['k'] for d in s['days'] if d['free'] and d['whole']][-1]; place = pg.evaluate("document.querySelector('#days').scrollLeft")
    tap(pg, f'.day[data-k="{pick}"]'); pg.wait_for_timeout(300)
    check('choosing another day: its hours show, and the strip stays where it was', pg.locator('.day[aria-pressed=true]').get_attribute('data-k') == pick and pg.locator('.slot').count() > 0 and abs(pg.evaluate("document.querySelector('#days').scrollLeft") - place) < 2)
    check('the arrow of the sign moves only when the strip opens', pg.evaluate("getComputedStyle(document.querySelector('#moreDays svg')).animationName") == 'none')
    pg.locator('.slot').first.click(); pg.wait_for_selector('#stDetails:not([hidden])'); pg.locator('[data-act=change-time]').click(); pg.wait_for_selector('.slot'); pg.wait_for_timeout(500)
    check('"change" on the time opens the strip on the chosen day', strip(pg)['whole'][0] == pick or pick in strip(pg)['whole'], strip(pg)['whole'])
    check('no errors', not pg.errs, pg.errs)
    ctx.close()

    print('9. the strip of days from the keyboard')
    ctx, pg = open_strip()
    pg.locator('.day[aria-pressed=true]').focus(); path = []
    for _ in range(len(free) + 3):
        pg.keyboard.press('Tab'); pg.wait_for_timeout(120)
        path.append(pg.evaluate("""() => { const e = document.activeElement, r = e.getBoundingClientRect(), m = document.querySelector('#moreDays'), s = document.querySelector('#days').getBoundingClientRect();
            const left = m.hidden ? s.left : m.getBoundingClientRect().right; return { act: e.dataset.act, k: e.dataset.k || null, seen: e.dataset.act !== 'day' || (r.left >= left - 1 && r.right <= s.right + 1) }; }"""))
        if path[-1]['act'] == 'slot': break
    check('Tab goes over the free days only, in order, and then to the hours', [x['k'] for x in path if x['act'] == 'day'] == [key(i) for i in free[1:]] and path[-1]['act'] == 'slot', path)
    check('the day with the focus is never hidden under the sign', all(x['seen'] for x in path), [x for x in path if not x['seen']])
    ctx.close()
    ctx, pg = open_strip()
    pg.locator('#moreDays').focus(); nxt = strip(pg)['hidden'][0]; pg.keyboard.press('Enter'); pg.wait_for_timeout(800)
    check('Enter on the sign brings the next free day and puts the focus on it', pg.evaluate('document.activeElement.dataset.k') == nxt and nxt in strip(pg)['whole'], (nxt, pg.evaluate('document.activeElement.outerHTML').split('>')[0]))
    for w in (390, 320):
        pg.set_viewport_size({'width': w, 'height': 844}); pg.wait_for_timeout(300); res = axe(pg, f'book/ the strip of days @{w}')
        check(f'axe: no violations on the strip of days @{w}', not res['violations'], [v['id'] for v in res['violations']])
        check(f'after the screen changed to {w}: no day is cut in half beside the sign', not any(d['cut'] for d in strip(pg)['days']), [d for d in strip(pg)['days'] if d['cut']])
    ctx.close()

    print('10. one free day in the whole month, and none')
    ctx, pg = open_strip(keep=[first]); s = strip(pg)
    check('one free day: it is chosen, and there is no sign', s['sign'] is None and s['whole'][0] == key(first) and pg.locator('.slot').count() > 0, (s['sign'], s['whole']))
    ctx.close()
    ctx, pg = open_strip(keep=[first, works[-1]]); s = strip(pg)
    check('one more free day at the end of the month: the sign says one day', s['sign'] == 'עוד יום פנוי', s['sign'])
    ctx.close()
    ctx, pg = open_strip(keep=[])
    check('no free day: she is sent to WhatsApp', 'אין שעות פנויות לטיפול הזה' in pg.locator('#timeBody').inner_text() and pg.locator('#timeBody a.btn').count() == 1 and not pg.errs, pg.errs)
    ctx.close()

    print('11. add-ons cost extra: said once, under the treatments, and with no sums')
    NOTE = 'המחיר לפני תוספות. פרנץ׳, ציורים ואבנים בתשלום נוסף.'
    def treatments(w=390, query='', ax=None):
        ctx = b.new_context(viewport={'width': w, 'height': 844}, device_scale_factor=2 if SHOTS else 1, locale='he-IL', timezone_id='Asia/Jerusalem')
        mock_backend(ctx)
        ctx.add_init_script("try { localStorage.setItem('sapinails.notice', '1'); %s } catch (e) {}" % (f"localStorage.setItem('sapinails.ax', JSON.stringify({json.dumps(ax)}));" if ax else ''))
        pg = ctx.new_page(); pg.goto(BASE + 'book/' + query); pg.wait_for_selector('.svc'); settle(pg)
        return ctx, pg
    for w, ax in ((320, None), (375, None), (390, None), (440, None), (1280, None), (390, {'size': 2}), (320, {'size': 2}), (390, {'contrast': True})):
        ctx, pg = treatments(w, ax=ax); tag = f'@{w}{" " + json.dumps(ax) if ax else ""}'
        n = pg.evaluate("""() => { const n = document.querySelector('#svcNote'), r = n.getBoundingClientRect(), last = [...document.querySelectorAll('.svc')].pop().getBoundingClientRect(), box = document.querySelector('#stService').getBoundingClientRect();
            return { text: n.textContent, under: r.top > last.bottom, inside: r.left > box.left && r.right < box.right && r.bottom < box.bottom, lines: [...n.children].map(e => e.getClientRects().length + ':' + Math.round(e.offsetHeight / parseFloat(getComputedStyle(e).lineHeight))), wide: document.documentElement.scrollWidth - innerWidth }; }""")
        check(f'{tag}: the line is under the treatments and inside their box', n['text'] == NOTE and n['under'] and n['inside'] and n['wide'] <= 0, n)
        # the smallest phone with the largest text has no room for the second sentence in one line
        check(f'{tag}: the line breaks only between the two sentences', set(n['lines']) == {'1:1'} or (w == 320 and ax and n['lines'] == ['1:1', '1:2']), n['lines'])
        if SHOTS: pg.locator('#stService').screenshot(path=str(SHOTS / f'11-treatments-{w}{"-" + "-".join(ax) if ax else ""}.png'))
        ctx.close()
    ctx, pg = treatments()
    check('a screen reader hears it together with the name of the list', pg.locator('.svc-list').get_attribute('aria-describedby') == 'svcNote')
    res = axe(pg, 'book/ the treatments @390'); check('axe: no violations', not res['violations'], [v['id'] for v in res['violations']])
    pg.locator('.svc').first.click(); pg.wait_for_selector('.slot')
    check('it goes away when a treatment is chosen', pg.locator('#svcNote').count() == 0)
    pg.locator('.slot').first.click(); pg.wait_for_selector('#addonsField:not([hidden])')
    check('the add-ons themselves have no price', pg.locator('#addons .chip').count() == 3 and '₪' not in pg.locator('#addonsField').inner_text(), pg.locator('#addonsField').inner_text())
    pg.locator('[data-act=change-service]').click(); check('and it is back with the list', pg.locator('#svcNote').inner_text() == NOTE)
    ctx.close()
    ctx, pg = treatments(query='?gift=1')
    check('a client who comes for her gift does not see it', pg.locator('#giftNote').is_visible() and pg.locator('#svcNote').count() == 0 and pg.locator('.svc-list').get_attribute('aria-describedby') is None)
    ctx.close()
    prices = [s['price'] for s in INFO['services']]
    for s in INFO['services']: s['price'] = None
    ctx, pg = treatments(); check('no prices in the list, no line about them', pg.locator('.svc').count() == 4 and pg.locator('#svcNote').count() == 0); ctx.close()
    for s, was in zip(INFO['services'], prices): s['price'] = was
    b.close()
print('\nFAILED:' if fails else '\nALL PASSED', fails or '')
sys.exit(1 if fails else 0)
