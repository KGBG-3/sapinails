"""Links from ads (2026-11-29): every ad links to /book/?ad=<name>, the booking carries the name to the server
(p_ad), and Sapir sees it on the booking and counted per ad in the settings. Against the stand-ins in
harness.py and admin_harness.py; nothing reaches the real database.
Run:  python3 tools/tests/check_ads.py   (add a folder name to keep screenshots there)"""
import sys, pathlib, datetime
from playwright.sync_api import sync_playwright
from harness import *
from admin_harness import fresh_state, mock_admin, login
SHOTS = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
if SHOTS: SHOTS.mkdir(parents=True, exist_ok=True)
fails = []
def check(name, cond, detail=''):
    print(('  ok   ' if cond else '  FAIL ') + name + (' :: ' + str(detail) if detail and not cond else ''))
    if not cond: fails.append(name)
SIX = {'p_service', 'p_start', 'p_name', 'p_phone', 'p_note', 'p_addons'}
DONE = 'הבקשה שלך נרשמה: לא יישלחו אלייך הזמנות לקבוע תור חדש.'
bookings = lambda calls: [b for n, b in calls if n == 'request_booking']


def axe_in(page, selectors, label):
    """axe on the new parts only: the rest of the admin screen has older findings that this change does not touch"""
    page.evaluate(axe_source())
    res = page.evaluate("""(sel) => axe.run({ include: sel.map(s => [s]) }, { preload: false, runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] } })
        .then(r => r.violations.map(v => v.id + ': ' + v.nodes.map(n => n.target.join(' ') + ' ' + (n.failureSummary || '').split('\\n').slice(1, 2).join('')).join(' | ')))""", selectors)
    print(f'--- axe on {selectors}: {label}: {res or "no violations"}')
    return res

with server(), sync_playwright() as pw:
    b = pw.chromium.launch()

    def book(query, server='new', tick=False, note=''):
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem')
        calls = []; ext = []; mock_backend(ctx, calls=calls, external=ext, server=server)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
        pg.on('console', lambda m: errs.append(m.text[:160]) if m.type == 'error' and 'status of 404' not in m.text and 'status of 503' not in m.text else None)
        pg.goto(BASE + 'book/' + query); pg.wait_for_selector('.svc')
        pg.locator('.svc').first.click(); pg.wait_for_selector('.slot')
        pg.locator('.slot').first.click(); pg.wait_for_selector('#stDetails:not([hidden])')
        ad_note = pg.locator('#adNote').is_visible()
        pg.fill('#fName', 'נועה ממודעה'); pg.fill('#fPhone', '050-123-4567')
        if note: pg.fill('#fNote', note)
        if tick: pg.locator('#fNoPromo').check()
        pg.click('#send'); pg.wait_for_timeout(900)
        bk = bookings(calls)
        res = pg.locator('#result')
        out = {'bk': bk, 'ad_note': ad_note, 'shown': res.is_visible(), 'text': res.inner_text() if res.is_visible() else '', 'errs': errs, 'ext': ext,
               'err_msg': pg.locator('#sendErr').inner_text() if pg.locator('#sendErr').is_visible() else ''}
        ctx.close()
        return out

    print('1. the booking page sends the ad from the link')
    r = book('?ad=video')
    check('?ad=video: one call, the six fields and p_ad', len(r['bk']) == 1 and set(r['bk'][0]) == SIX | {'p_ad'} and r['bk'][0]['p_ad'] == 'video', r['bk'])
    check('?ad=video: booked, no errors, nothing asked from outside', r['shown'] and not r['errs'] and not r['ext'], (r['errs'], r['ext']))
    check('?ad=video: the note under the form says the ad name is kept with the booking', r['ad_note'])
    r = book('?ad=Video%20Reel!!')
    check('capitals, spaces and signs are cleaned the way the database cleans them', len(r['bk']) == 1 and r['bk'][0].get('p_ad') == 'videoreel', r['bk'])
    r = book('?ad=video&fbclid=IwAR0abc&utm_source=ig')
    check('the extra parameters Instagram adds do not get in the way', len(r['bk']) == 1 and r['bk'][0].get('p_ad') == 'video', r['bk'])
    for q, label in (('', 'no ad'), ('?ad=', 'an empty ad'), ('?ad=%D7%95%D7%99%D7%93%D7%90%D7%95', 'Hebrew only'), ('?gift=1', 'the gift link')):
        r = book(q)
        check(f'{label}: the page sends what it always sent (no p_ad)', len(r['bk']) == 1 and 'p_ad' not in r['bk'][0] and r['shown'], r['bk'] and sorted(r['bk'][0]))
        check(f'{label}: no note about an ad', not r['ad_note'])
    r = book('?ad=post', tick=True)
    check('with the box: p_no_promo and p_ad in one call', len(r['bk']) == 1 and set(r['bk'][0]) == SIX | {'p_no_promo', 'p_ad'} and r['bk'][0]['p_ad'] == 'post', r['bk'])
    check('with the box: she is told it was taken', DONE in r['text'])

    print('2. a server that does not know the ad yet')
    r = book('?ad=video', server='nov15')
    check('2026-11-15 server: the call with p_ad, then the six fields', len(r['bk']) == 2 and 'p_ad' in r['bk'][0] and set(r['bk'][1]) == SIX, [sorted(x) for x in r['bk']])
    check('2026-11-15 server: booked', r['shown'])
    r = book('?ad=video', server='nov15', tick=True, note='ורוד')
    check('2026-11-15 server with the box: then p_no_promo without the ad', len(r['bk']) == 2 and set(r['bk'][1]) == SIX | {'p_no_promo'} and r['bk'][1]['p_note'] == 'ורוד', [sorted(x) for x in r['bk']])
    check('2026-11-15 server with the box: booked and told', r['shown'] and DONE in r['text'])
    r = book('?ad=video', server='old', tick=True, note='ורוד')
    check('older server with the box: three calls, the last one with the request in the note',
          len(r['bk']) == 3 and set(r['bk'][2]) == SIX and r['bk'][2]['p_note'] == 'ביקשה לא לקבל הזמנות לקבוע תור. ורוד', [sorted(x) for x in r['bk']])
    check('older server with the box: booked and told', r['shown'] and DONE in r['text'])
    r = book('?ad=video', server='old')
    check('older server without the box: two calls, then booked', len(r['bk']) == 2 and set(r['bk'][1]) == SIX and r['shown'], [sorted(x) for x in r['bk']])
    r = book('?ad=video', server='down')
    check('server down: one call only, and she can try again', len(r['bk']) == 1 and 'אין חיבור' in r['err_msg'] and not r['shown'], (len(r['bk']), r['err_msg']))

    print('3. the admin screen')
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2 if SHOTS else 1, locale='he-IL', timezone_id='Asia/Jerusalem')
    state = fresh_state(); calls = []; ext = []
    now = datetime.datetime.now(datetime.timezone.utc).replace(second=0, microsecond=0)
    iso = lambda d: d.isoformat().replace('+00:00', 'Z')
    def appt(i, name, phone, status, ad, days):
        s = (now + datetime.timedelta(days=days)).replace(hour=15, minute=0)
        return {'id': i, 'service_id': 'gel', 'service_name': 'לק ג׳ל (כולל מניקור)', 'name': name, 'phone': phone, 'note': '', 'addons': [],
                'starts_at': iso(s), 'ends_at': iso(s + datetime.timedelta(minutes=90)), 'status': status, 'is_new': True, 'client_id': None,
                'punched': False, 'price': 130, 'source': 'online', 'no_promo': False, 'ad': ad, 'created_at': iso(now - datetime.timedelta(hours=3)),
                'reminded_at': None, 'notified_at': None}
    state['appointments'] += [appt('a-v1', 'רוני ממודעה', '050-701-0001', 'pending', 'video', 3), appt('a-v2', 'גלי ממודעה', '050-701-0002', 'confirmed', 'video', 4),
                              appt('a-p1', 'מיה מפוסט', '050-701-0003', 'confirmed', 'post', 5), appt('a-x1', 'שני מטיקטוק', '050-701-0004', 'pending', 'tiktok', 6),
                              appt('a-n1', 'דנה בלי מודעה', '050-701-0005', 'pending', None, 7)]
    for a in state['appointments']: a.setdefault('no_promo', False); a.setdefault('ad', None)
    mock_admin(ctx, state, calls, ext)
    pg = ctx.new_page(); errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text[:200]) if m.type in ('error', 'warning') and 'ERR_FAILED' not in m.text else None)
    pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
    login(pg)
    sheet = lambda: pg.locator('#sheets .layer').last

    req = lambda i: pg.locator('.req', has=pg.locator(f'[data-id={i}]')).first
    check('pending request from the video ad is tagged', 'ממודעה · סרטון' in req('a-v1').inner_text(), req('a-v1').inner_text())
    check('an ad name not on the list is shown as it came', 'ממודעה · tiktok' in req('a-x1').inner_text(), req('a-x1').inner_text())
    check('a request without an ad has no tag', 'ממודעה' not in req('a-n1').inner_text(), req('a-n1').inner_text())
    res = axe_in(pg, ['.pending'], 'admin: pending requests with ad tags')
    check('axe: no violations in the pending requests', not res, res)
    if SHOTS: settle(pg); pg.locator('.pending').screenshot(path=str(SHOTS / '1-pending.png'))
    pg.locator('[data-act=appt-open][data-id=a-v1]').first.click(); pg.wait_for_timeout(300)
    txt = sheet().inner_text()
    check('the booking says which ad it came from', 'ממודעה · סרטון' in txt and 'באתר, מהקישור של המודעה «סרטון»' in txt, txt[:400])
    if SHOTS: sheet().screenshot(path=str(SHOTS / '2-sheet.png'))
    res = axe_in(pg, ['#sheets .appt-tags', '#sheets .info'], 'admin: booking sheet with an ad')
    check('axe: no violations in the tags and details of the sheet', not res, res)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
    pg.locator('[data-act=appt-open][data-id=a-n1]').first.click(); pg.wait_for_timeout(300)
    txt = sheet().inner_text()
    check('a booking without an ad: no tag, and "נקבע: באתר" as before', 'ממודעה' not in txt and 'המודעה' not in txt and 'באתר ·' in txt, txt[:400])
    pg.keyboard.press('Escape'); pg.wait_for_timeout(250)

    pg.click('.tab[data-v=more]'); pg.wait_for_timeout(350)
    more = pg.locator('#vMore')
    t = more.inner_text()
    check('settings: a section with the ad links', 'קישורים למודעות' in t, t[:300])
    boxes = more.locator('.ad-box')
    check('settings: a box for the video, one for the post, and one for the other names', boxes.count() == 3, boxes.count())
    vt, pt, ot = (boxes.nth(i).inner_text() for i in range(3))
    check('video: its own link', 'https://kgbg-3.github.io/sapinails/book/?ad=video' in vt, vt)
    check('video: two requests, one approved', '2 בקשות · אחת אושרה' in vt, vt)
    check('post: its own link and one request, approved', 'https://kgbg-3.github.io/sapinails/book/?ad=post' in pt and 'בקשה אחת · אחת אושרה' in pt, pt)
    check('the other name is counted on its own', 'tiktok' in ot and 'בקשה אחת · 0 אושרו' in ot, ot)
    copy = boxes.nth(0).locator('[data-act=copy-text]')
    check('the copy button carries the link', copy.get_attribute('data-v') == 'https://kgbg-3.github.io/sapinails/book/?ad=video', copy.get_attribute('data-v'))
    order = pg.evaluate("""() => [...document.querySelectorAll('#vMore .section-title h2')].map(h => h.textContent)""")
    check('the ad links come right after the booking page link', order[:2] == ['דף קביעת התורים', 'קישורים למודעות'], order)
    if SHOTS: settle(pg); more.locator('.section-title', has_text='קישורים למודעות').scroll_into_view_if_needed(); pg.screenshot(path=str(SHOTS / '3-settings.png'))
    for w in (390, 320):
        pg.set_viewport_size({'width': w, 'height': 844}); pg.wait_for_timeout(250)
        res = axe_in(pg, ['#vMore .ad-box'], f'admin: the ad links @{w}')
        check(f'axe: no violations in the ad links @{w}', not res, res)
        check(f'settings: nothing wider than the screen @{w}', pg.evaluate('document.documentElement.scrollWidth') <= w, pg.evaluate('document.documentElement.scrollWidth'))
    # with no ads in the bookings: the links are there, with "no bookings yet"
    state['appointments'][:] = [a for a in state['appointments'] if not a.get('ad')]
    pg.reload(); pg.wait_for_selector('#tabbar:not([hidden])'); pg.wait_for_timeout(500)
    pg.click('.tab[data-v=more]'); pg.wait_for_timeout(350)
    boxes = pg.locator('#vMore .ad-box')
    check('no ads yet: two boxes, each says no bookings yet', boxes.count() == 2 and all('עוד אין תורים מהקישור הזה' in boxes.nth(i).inner_text() for i in range(2)), boxes.count())
    check('no console errors', not errs, errs)
    check('only the fonts were asked from outside', set(e.split('?')[0] for e in ext) <= {'https://fonts.googleapis.com/css2'}, set(ext))
    ctx.close()
    b.close()
print('\nFAILED:' if fails else '\nALL PASSED', fails or '')
sys.exit(1 if fails else 0)
