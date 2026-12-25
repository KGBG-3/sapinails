#!/usr/bin/env python3
"""The files that search engines ask for, and the page for a wrong address:
robots.txt, sitemap.xml (with the work photos, for Google Images), 404.html, and the search tags at the top of book/index.html.
Run from the repository root, last, after build_site.py and build_pages.py:  python3 tools/site/build_seo.py
"""
import datetime, pathlib, re, subprocess, sys, urllib.parse, zoneinfo
from xml.sax.saxutils import escape
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import seo

ROOT = pathlib.Path(__file__).resolve().parents[2]
VER, CSS_VER = '1', '3'            # assets/fonts.css + site.css + site.js, assets/card.css
PAGES = ['', 'book/']              # the pages people should find in a search. A new page that should be found goes here too.


def write(name, text):
    (ROOT / name).write_text(text, encoding='utf-8'); print('wrote', name, len(text.encode()), 'bytes')


# ---------- the booking page's search tags (the rest of that page is edited by hand) ----------
BOOK = ('<!-- search tags: written by tools/site/build_seo.py -->\n'
        + seo.head('book/', 'קביעת תור ללק ג׳ל ובניית ציפורניים בתל אביב | sapinails.il',
                   'קביעת תור אונליין אצל ספיר, בקליניקה פרטית בתל אביב: בוחרים טיפול (לק ג׳ל, בנייה בג׳ל או מניקור), יום ושעה פנויה, והתור נשמר.',
                   share_title='קביעת תור · sapinails.il 💅', share_desc='בוחרים טיפול, יום ושעה פנויה, והתור נשמר.')
        + seo.crumbs_ld('קביעת תור', 'book/') + '<!-- /search tags -->')
page = (ROOT / 'book/index.html').read_text(encoding='utf-8')
page, n = re.subn(r'<!-- search tags: .*?<!-- /search tags -->', lambda m: BOOK, page, flags=re.S)
if n != 1: raise SystemExit(f'book/index.html: expected one "search tags" block, found {n}')
write('book/index.html', page)

# ---------- robots.txt ----------
# tools/ and supabase/ are the site's sources, not pages (tools/site/source.html is almost a copy of the home page).
# The admin screen and the club cards are not listed here: they say noindex themselves, and Google has to be able to read that.
write('robots.txt', f'User-agent: *\nAllow: /\nDisallow: /tools/\nDisallow: /supabase/\n\nSitemap: {seo.SITE}/sitemap.xml\n')


# ---------- sitemap.xml ----------
def changed(path):
    """The day the page last changed: today when it differs from the last commit, else the day of its last commit."""
    git = lambda *a: subprocess.run(['git', '-C', str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    if git('status', '--porcelain', '--', path) or not git('log', '-1', '--format=%cs', '--', path):
        return datetime.datetime.now(zoneinfo.ZoneInfo('Asia/Jerusalem')).date().isoformat()
    return git('log', '-1', '--format=%cs', '--', path)


urls = ''
for p in PAGES:
    text = (ROOT / p / 'index.html').read_text(encoding='utf-8')
    photos = [f for f in dict.fromkeys(re.findall(r'<img src="(?:\.\./)*(img/[^"]+)"', text)) if not f.startswith('img/hand/')]   # photos of real work only
    urls += (f'  <url>\n    <loc>{seo.SITE}/{p}</loc>\n    <lastmod>{changed((p or "") + "index.html")}</lastmod>\n'
             + ''.join(f'    <image:image><image:loc>{escape(seo.SITE + "/" + f)}</image:loc></image:image>\n' for f in photos) + '  </url>\n')
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + urls + '</urlset>\n')

# ---------- 404.html: GitHub Pages shows it for any address that does not exist, at any depth, so every address in it starts at the root ----------
WA = 'https://api.whatsapp.com/send?phone=972543439530&amp;text=' + urllib.parse.quote('היי ספיר, קישור באתר לא נפתח לי')
CAL = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4"/></svg>'
write('404.html', f"""<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
{seo.head('', 'הדף לא נמצא · sapinails.il', 'הדף הזה לא קיים. מכאן אפשר לקבוע תור או לעבור לדף הבית של sapinails.il.', noindex=True)}<meta name="theme-color" content="#FAE9EE">
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/fonts.css?v={VER}">
<link rel="stylesheet" href="/assets/card.css?v={CSS_VER}">
<style>
.lost{{min-height:100vh;min-height:100svh;justify-content:center;gap:26px}}
.lost .brand{{text-decoration:none}}
.lost .sub{{text-wrap:balance}}
.lost .more{{display:flex;flex-wrap:wrap;justify-content:center;gap:8px 20px;margin:0;font-weight:700}}
.lost .more a{{color:var(--accent-hover);text-underline-offset:3px}}
</style>
<link rel="stylesheet" href="/assets/site.css?v={VER}">
<script src="/assets/site.js?v={VER}"></script>
</head>
<body>
<a class="skip" href="#top">דילוג לתוכן הראשי</a>
<div class="decos" aria-hidden="true"><img class="deco deco-a" src="/assets/rose.svg?v=2" alt="" width="173" height="132"><img class="deco deco-b" src="/assets/stem.svg?v=2" alt="" width="287" height="154"></div>
<main class="page lost" id="top" tabindex="-1">
  <header class="intro">
    <a class="brand" dir="ltr" href="/" aria-label="sapinails.il, לדף הבית">sapinails.il</a>
    <h1 class="title">הדף הזה לא נמצא</h1>
    <p class="sub">אולי הקישור השתנה, או שנפלה בו טעות קטנה. מכאן אפשר להמשיך:</p>
  </header>
  <div class="actions">
    <a class="btn primary" href="/book/">{CAL}לקביעת תור</a>
    <a class="btn line" href="/">לדף הבית</a>
  </div>
  <p class="more"><a href="/#services">מחירון</a><a href="/#gallery">עבודות</a><a href="{WA}" target="_blank" rel="noopener noreferrer">וואטסאפ לספיר<span class="ax-sr"> (נפתח בחלון חדש)</span></a></p>
</main>
</body>
</html>
""")
