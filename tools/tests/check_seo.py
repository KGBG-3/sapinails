"""Check what search engines read: titles, descriptions, canonical addresses, headings, photos, business data, sitemap and robots.txt.
Run after every change to a page, before uploading:  python3 tools/tests/check_seo.py     (the last part needs Playwright with Chromium)
"""
import html, json, pathlib, re, sys, urllib.parse, urllib.robotparser
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright
from harness import *
sys.path.insert(0, str(REPO / 'tools/site'))
import seo

FOUND = {'': 'index.html', 'book/': 'book/index.html'}                                   # pages people should find in a search: in the sitemap
INFO_PAGES = {f'{f}/': f'{f}/index.html' for f in ('accessibility', 'privacy', 'terms')}  # may be found, not in the sitemap
HIDDEN = ['404.html', 'admin/index.html', 'k/6/0/index.html', 'k/6/3/index.html', 'k/12/12/index.html']
bad = []
def check(ok, what):
    if not ok: bad.append(what)
def text(x): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()
def meta(page, name): return [html.unescape(v) for v in re.findall(rf'<meta (?:name|property)="{re.escape(name)}" content="([^"]*)"', page)]
def local(url): return REPO / urllib.parse.unquote(urllib.parse.urlsplit(url).path.lstrip('/'))

titles, descs = {}, {}
for path, file in {**FOUND, **INFO_PAGES}.items():
    page = (REPO / file).read_text(encoding='utf-8')
    t, d = re.findall(r'<title>(.*?)</title>', page), meta(page, 'description')
    check(len(t) == 1 and 15 <= len(t[0]) <= 65, f'{file}: title {t}')
    check(len(d) == 1 and 60 <= len(d[0]) <= 165, f'{file}: description {[len(x) for x in d]} characters')
    check(t[0] not in titles, f'{file}: same title as {titles.get(t[0])}'); titles[t[0]] = file
    check(d[0] not in descs, f'{file}: same description as {descs.get(d[0])}'); descs[d[0]] = file
    check(re.findall(r'<link rel="canonical" href="([^"]*)"', page) == [f'{seo.SITE}/{path}'], f'{file}: canonical address')
    check(meta(page, 'og:url') == [f'{seo.SITE}/{path}'], f'{file}: og:url')
    check(len(meta(page, 'robots')) == 1 and 'noindex' not in meta(page, 'robots')[0], f'{file}: robots {meta(page, "robots")}')
    check(all(local(u).is_file() for u in meta(page, 'og:image')) and meta(page, 'og:image'), f'{file}: the share picture is missing')
    h1 = [text(x) for x in re.findall(r'<h1[^>]*>(.*?)</h1>', page, re.S)]
    check(len(h1) == 1 and h1[0], f'{file}: exactly one h1, found {h1}')
    levels = [int(x) for x in re.findall(r'<h([1-6])\b', page.split('<script>')[0])]
    check(all(b - a <= 1 for a, b in zip(levels, levels[1:])), f'{file}: a heading level is skipped {levels}')
    for img in re.findall(r'<img\b[^>]*>', page.split('<script>\n(() =>')[0]):
        at = dict(re.findall(r'([\w-]+)="([^"]*)"', img))
        if 'class' in at and 'deco' in at['class']: continue
        for u in [at['src']] + [x.split()[0] for x in at.get('srcset', '').split(',') if x.strip()]:
            check((REPO / file).parent.joinpath(u.split('?')[0]).resolve().is_file(), f'{file}: missing photo {u}')
            check(not re.search(r'/(w\d\d|sapir)-\d+\.', u), f'{file}: {u} has no describing name (PHOTOS in tools/site/seo.py)')
        work = any(f'/{name}-{slug}-' in at['src'] for name, slug in seo.PHOTOS.items())   # a photo of Sapir's work; a drawing may have an empty description
        check('alt' in at and (len(at['alt']) >= 12 or not work), f'{file}: no description for {at["src"]}')
        check(at.get('width') and at.get('height'), f'{file}: no width and height for {at["src"]}')
for file in HIDDEN:
    check('noindex' in ' '.join(meta((REPO / file).read_text(encoding='utf-8'), 'robots')), f'{file}: should say noindex')

# the home page: the words people search for are in the title, the main heading and the text of the page itself
home = (REPO / 'index.html').read_text(encoding='utf-8')
title, h1 = re.search(r'<title>(.*?)</title>', home)[1], text(re.search(r'<h1[^>]*>(.*?)</h1>', home, re.S)[1])
for word in ('לק ג׳ל', 'בניית ציפורניים', 'תל אביב'): check(word in title, f'home: "{word}" is not in the title')
for word in ('ציפורניים', 'תל אביב'): check(word in h1, f'home: "{word}" is not in the h1, which is: {h1}')
body = text(re.sub(r'<(script|style)\b.*?</\1>', ' ', home[home.index('<body'):], flags=re.S))
for word in ('לק ג׳ל', 'בניית ציפורניים', 'מניקור', 'תל אביב', 'טכנאית ציפורניים'): check(word in body, f'home: "{word}" is not in the text')

# the business data: valid, and the same as what is written on the page
def ld(page): return [json.loads(x) for x in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S)]
def shop_of(blocks): return next(n for b in blocks for n in b.get('@graph', [b]) if n['@type'] == 'NailSalon')
def shop_checks(shop, rows, where):
    check(all(shop.get(k) for k in ('name', 'url', 'telephone', 'image', 'address', 'priceRange', 'openingHoursSpecification', 'sameAs')), f'{where}: a business field is missing')
    check('aggregateRating' not in shop and 'review' not in shop, f'{where}: ratings about ourselves are against Google\'s rules')
    got = [(o['itemOffered']['name'], o['price']) for o in shop['hasOfferCatalog']['itemListElement']]
    check(got == rows, f'{where}: prices in the data {got}, on the page {rows}')
    check(len({h['dayOfWeek'] for h in shop['openingHoursSpecification']}) == 7, f'{where}: seven days of opening hours')
shop = shop_of(ld(home))
shop_checks(shop, [(n, p) for n, _, p in seo.treatments(home)], 'index.html')
for u in shop['image'] + [shop['logo']]: check(local(u).is_file(), f'business data: missing {u}')
check([b['@type'] for b in ld((REPO / 'book/index.html').read_text(encoding='utf-8'))] == ['BreadcrumbList'], 'book/: breadcrumb data')

# sitemap and robots
ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9', 'i': 'http://www.google.com/schemas/sitemap-image/1.1'}
tree = ET.parse(REPO / 'sitemap.xml').getroot()
check([u.text for u in tree.findall('s:url/s:loc', ns)] == [f'{seo.SITE}/{p}' for p in FOUND], 'sitemap.xml: pages')
photos = [u.text for u in tree.findall('s:url/i:image/i:loc', ns)]
check(len(photos) == len(set(photos)) and all(local(u).is_file() for u in photos), 'sitemap.xml: photos')
check({f'{seo.SITE}/{s}' for s, _ in seo.gallery(home)} <= set(photos), 'sitemap.xml: a work photo is missing. Run build_seo.py')
rp = urllib.robotparser.RobotFileParser(); rp.parse((REPO / 'robots.txt').read_text().splitlines())
for u in [f'{seo.SITE}/{p}' for p in FOUND] + photos + meta(home, 'og:image') + [f'{seo.SITE}/favicon.ico', f'{seo.SITE}/k/6/0/', f'{seo.SITE}/admin/']:
    check(rp.can_fetch('Googlebot', u), f'robots.txt blocks {u}')
check(rp.site_maps() == [f'{seo.SITE}/sitemap.xml'], 'robots.txt: sitemap')

# in the browser: the live prices and hours reach the business data, and the photos and the 404 page load
with server(), sync_playwright() as pw:
    b = pw.chromium.launch(); ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, locale='he-IL'); mock_backend(ctx)
    pg = ctx.new_page(); lost = []
    pg.on('response', lambda r: lost.append(r.url) if r.status >= 400 else None)
    pg.goto(BASE); pg.wait_for_load_state('networkidle'); settle(pg)
    live = shop_of([json.loads(pg.evaluate("document.getElementById('ld').textContent"))])
    rows = [tuple(x) for x in pg.evaluate("[...document.querySelectorAll('#svcRows .row')].map(r => [r.querySelector('.nm').textContent, Number(r.querySelector('.pr').textContent.replace(/[^0-9]/g, ''))])")]
    shop_checks(live, rows, 'live')
    want = [(seo.DAYS[int(d)], w['from'], w['to']) for d, ws in INFO['settings']['hours'].items() for w in (ws or [{'from': '00:00', 'to': '00:00'}])]
    check([(h['dayOfWeek'], h['opens'], h['closes']) for h in live['openingHoursSpecification']] == want, 'live: opening hours in the business data')
    n = pg.evaluate("[...document.images].filter(i => i.getAttribute('src') && !i.naturalWidth).map(i => i.src)")
    check(not n and not lost, f'photos that did not load: {n} {lost}')
    pg.goto(BASE + '404.html'); pg.wait_for_load_state('networkidle')
    check(not lost and pg.locator('h1').count() == 1, f'404.html: {lost}')
    b.close()

print('PROBLEMS:', len(bad))
for x in bad: print('  ', x)
sys.exit(1 if bad else 0)
