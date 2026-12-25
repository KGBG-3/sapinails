#!/usr/bin/env python3
"""Build the public home page (index.html) from the site design (tools/site/source.html).

The design was made as a page in Claude. This adds what the public version needs:
a real document head with share tags, the work photos, booking buttons that go to book/,
prices and opening hours read live from the booking system, a photo viewer,
fonts served from the site itself, and the accessibility work (skip link, keyboard-safe
menu and photo viewer, readable colours, links to the accessibility, privacy and terms pages).
The opening, choosing a set and the set machine (the hand with the nails that change) are in tools/site/hand/;
their pictures are made by tools/hand/.
What search engines read (title, description, photo names, business data) is in seo.py.
Run from the repository root:  python3 tools/site/build_site.py   and then  python3 tools/site/build_seo.py
"""
import json, pathlib, re, sys, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import seo

ROOT = pathlib.Path(__file__).resolve().parents[2]
src = (ROOT / 'tools/site/source.html').read_text(encoding='utf-8')
WA = 'https://wa.me/972543439530'
WA_HELLO = WA + '?text=%D7%94%D7%99%D7%99%20%D7%A1%D7%A4%D7%99%D7%A8%2C%20%D7%90%D7%A9%D7%9E%D7%97%20%D7%9C%D7%A7%D7%91%D7%95%D7%A2%20%D7%AA%D7%95%D7%A8'
WA_CANCEL = 'https://api.whatsapp.com/send?phone=972543439530&amp;text=' + urllib.parse.quote('היי ספיר, אשמח לבטל או לשנות תור')
CAL = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4"/></svg>'
NEW_TAB = '<span class="ax-sr"> (נפתח בחלון חדש)</span>'
VER = '1'   # for assets/fonts.css, site.css, site.js


def sub(text, old, new, count=1):
    n = text.count(old)
    if n != count:
        raise SystemExit(f'expected {count} match(es), found {n}: {old[:90]!r}')
    return text.replace(old, new)


# ---------- split the design into head styles and body ----------
style_start = src.index('<style>')
style_end = src.index('</style>') + len('</style>')
css = src[style_start:style_end]
body = src[src.index('<svg class="defs"'):].rstrip()

# ---------- colours that are readable on the pink background (contrast of 4.5:1 and up) ----------
css = sub(css, '--ink-3:#A48D98', '--ink-3:#7A5A68')
css = sub(css, ':focus-visible{outline:3px solid var(--rose);outline-offset:3px}', ':focus-visible{outline:3px solid var(--rose-ink);outline-offset:3px}')

# ---------- gallery layout: the special designs large, the classic ones small ----------
css = sub(css, '''.gal{columns:2;column-gap:14px}
@media (min-width:760px){.gal{columns:3;column-gap:18px}}
.gal-item{break-inside:avoid;margin-bottom:14px;border-radius:20px;overflow:hidden}
@media (min-width:760px){.gal-item{margin-bottom:18px}}
.gal-item .ph{width:100%}
.r-45{aspect-ratio:4/5}.r-11{aspect-ratio:1/1}.r-34{aspect-ratio:3/4}.r-23{aspect-ratio:2/3}
''', '''.gal{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:12px}
.gal-item{position:relative;width:100%;margin:0;border-radius:20px;overflow:hidden}
.g-l{grid-column:span 6;aspect-ratio:4/5}
.g-m{grid-column:span 3;aspect-ratio:4/5}
.g-s{grid-column:span 2;aspect-ratio:1/1;border-radius:16px}
.gal-item .ph{position:absolute;inset:0;width:100%;height:100%}
@media (min-width:760px){
  .gal{grid-template-columns:repeat(12,minmax(0,1fr));gap:18px}
  .g-l{grid-row:span 2;aspect-ratio:auto}
  .g-s{border-radius:20px}
}
''')

# ---------- the words people search for are also in the text about Sapir ----------
body = sub(body, 'טכנאית ציפורניים, עם קליניקה פרטית וקטנה בתל אביב. אני מקבלת לקוחה אחת בכל פעם, כדי שכל טיפול יקבל את מלוא הזמן ותשומת הלב.',
           'טכנאית ציפורניים, עם קליניקה פרטית וקטנה בתל אביב. אני עושה לק ג׳ל, בניית ציפורניים, מניקור ועיצובים, ומקבלת לקוחה אחת בכל פעם, כדי שכל טיפול יקבל את מלוא הזמן ותשומת הלב.')
# ---------- booking buttons go to the booking page ----------
wa_btn = re.compile(r'<a class="btn btn-rose( hdr-cta)?" href="' + re.escape(WA_HELLO) + r'" target="_blank" rel="noopener noreferrer">(.*?)</a>', re.S)
found = wa_btn.findall(body)
assert len(found) == 4, len(found)
wa_icon = re.search(r'<svg viewBox="0 0 24 24" aria-hidden="true">.*?</svg>', found[1][1], re.S).group(0)
def to_book(m):
    if m.group(1):
        return '<a class="btn btn-rose hdr-cta" href="book/">לקביעת תור</a>'
    return f'<a class="btn btn-rose" href="book/">{CAL}לקביעת תור</a>'
body = wa_btn.sub(to_book, body)

# ---------- contact: booking first, WhatsApp for questions ----------
body = sub(body, '<h2 class="h-display" id="ct-h">הכי פשוט בוואטסאפ</h2>', '<h2 class="h-display" id="ct-h">קביעת תור</h2>')
body = sub(body, '<p>כותבים מה רוצים לעשות, מצרפים תמונה של הציפורניים, ומתאמים שעה. ללקוחות חדשות התור נשמר אחרי המקדמה.</p>',
           '<p>בוחרים טיפול, יום ושעה פנויה, והתור נשמר. לקוחה חדשה? אחרי הבקשה שולחים לי תמונה של הציפורניים, והתור מאושר אחרי המקדמה. לשאלות אני בוואטסאפ.</p>')
body = sub(body, f'<a class="btn btn-rose" href="book/">{CAL}לקביעת תור</a>\n        <a class="btn btn-line" href="https://www.instagram.com/sapinails.il/"',
           f'<a class="btn btn-rose" href="book/">{CAL}לקביעת תור</a>\n        <a class="btn btn-line" href="{WA}" target="_blank" rel="noopener noreferrer">{wa_icon}וואטסאפ</a>\n        <a class="btn btn-line" href="https://www.instagram.com/sapinails.il/"')
body = sub(body, '<span class="phone" dir="ltr">054-343-9530</span><button type="button" class="copy" id="copyPhone">',
           '<a class="phone" dir="ltr" href="tel:+972543439530">054-343-9530</a><button type="button" class="copy" id="copyPhone" aria-label="העתקה של מספר הטלפון">')
body = sub(body, '<div class="ct-row"><span class="k">איפה</span><span class="v"><span>תל אביב · הכתובת המדויקת נשלחת אחרי קביעת התור</span></span></div>',
           '<div class="ct-row"><span class="k">איפה</span><span class="v"><span>תל אביב · הכתובת המדויקת נשלחת אחרי קביעת התור</span></span></div>\n'
           '      <div class="ct-row"><span class="k">הגעה ונגישות</span><span class="v"><span>קומה שנייה בלי מעלית · חניה ברחוב · <a href="accessibility/">הצהרת נגישות</a></span></span></div>')

# ---------- opening hours: live from the booking system (this text shows until it loads) ----------
body = sub(body, '<span class="todo-txt">[ימים ושעות]</span>',
           '<span class="hours" id="hours"><span>ראשון עד חמישי, לפי השעות הפנויות <a href="book/">בדף התורים</a></span></span>')

# ---------- prices: the treatments come live from the booking system ----------
body = sub(body, '<div class="rows"><div class="row"><div class="row-t"><span class="nm">לק ג׳ל</span>',
           '<div class="rows" id="svcRows"><div class="row"><div class="row-t"><span class="nm">לק ג׳ל</span>')

# ---------- photos ----------
ABOUT_ALT = 'הידיים של ספיר: ציפורניים ארוכות בלבן חלבי עם פפיונים קטנים, ליד פרחים סגולים'
body = sub(body, '<div class="studio-photo ph"><span class="ph-l">תמונה: הסטודיו</span></div>',
           f'<div class="studio-photo ph has-img"><img src="{seo.photo("sapir")}" srcset="{seo.srcset("sapir")}" sizes="(min-width:900px) 480px, 90vw" width="720" height="900" alt="{ABOUT_ALT}" loading="lazy" decoding="async"></div>')
# The special designs come first and large, the classic colours and French tips follow, small.
# Tile sizes: l = the full width on a phone, half the width and two rows on a computer; m = a half, a quarter; s = a third, a sixth.
# The rows come out full on both only in this pattern: l mmmmmm l mm, and then s in sixes. Check it again when adding or moving a work.
WORKS = [  # photo, tile size, width x height of the 640 file, what stays in view when the tile cuts the photo, description
    # The description is what Google Images and screen readers get: say it is nails, then the colour and the design that are really in the photo.
    ('w16', 'l', 640, 800, '', 'ציפורניים בוורוד בהיר עם קצוות נצנצים ברוז גולד, בין פפיונים מסאטן'),
    ('w14', 'm', 640, 800, '', 'ציפורניים בבורדו עם מסגרת של נקודות בהירות'),
    ('w12', 'm', 640, 853, '', 'ציפורניים בוורוד עז, עם דוגמת נמר על שתיים מהן'),
    ('w11', 'm', 640, 640, '0 50%', 'ציפורניים בלבן חלבי עם פפיון קטן ופנינים'),
    ('w07', 'm', 640, 853, '', 'ציפורניים בלבן שמנת עם דוגמת חיה בשחור'),
    ('w04', 'm', 640, 640, '80% 50%', 'ציפורניים בניוד עם נקודות לבנות על שחור'),
    ('w05', 'm', 640, 640, '20% 50%', 'ציפורניים בוורוד פוקסיה: עיצוב שיש ופרנץ׳ צבעוני'),
    ('w03', 'l', 640, 853, '', 'ציפורניים בעיצוב פסטל עם רוחות קטנות ונצנצים'),
    ('w15', 'm', 640, 800, '', 'ציפורניים בניוד עם קצוות נצנצים'),
    ('w13', 'm', 640, 853, '', 'ציפורניים עם פרנץ׳ אדום על בסיס ניוד'),
    ('w02', 's', 640, 640, '', 'לק ג׳ל אדום בוהק, ציפורניים מחודדות'),
    ('w06', 's', 640, 853, '50% 85%', 'ציפורניים עם פרנץ׳ לבן על בסיס ורוד'),
    ('w01', 's', 640, 640, '', 'ציפורניים ארוכות בלבן חלבי עם קצוות לבנים ואבנים קטנות'),
    ('w08', 's', 640, 800, '50% 60%', 'ציפורניים בניוד אפרסק טבעי'),
    ('w10', 's', 640, 800, '50% 10%', 'ציפורני סטילטו ארוכות בלבן חלבי ובצהוב חמאה'),
    ('w09', 's', 640, 853, '50% 60%', 'ציפורניים עם פרנץ׳ עדין על בסיס ורוד'),
]
SIZES = {  # how wide each tile is on the screen, so the phone picks the right file
    'l': '(min-width:1120px) 511px, (min-width:760px) 47vw, calc(100vw - 40px)',
    'm': '(min-width:1120px) 247px, (min-width:760px) 23vw, 45vw',
    's': '(min-width:1120px) 158px, (min-width:760px) 15vw, 29vw',
}
for n, *_ in WORKS:
    for w in seo.widths(n):
        assert (ROOT / seo.photo(n, w)).exists(), f'missing {seo.photo(n, w)}: run make_webp.py'
gal = ''.join(
    f'<figure class="gal-item g-{t}"><button type="button" class="ph has-img zoom" data-id="{n}" data-full="{seo.photo(n)}" aria-label="הגדלה: {alt}">'
    f'<img src="{seo.photo(n)}" srcset="{seo.srcset(n)}" sizes="{SIZES[t]}" width="{w}" height="{h}" alt="{alt}" loading="lazy" decoding="async"'
    + (f' style="object-position:{pos}"' if pos else '') + '></button></figure>'
    for n, t, w, h, pos, alt in WORKS)
body, k = re.subn(r'<div class="gal">.*?</div></div></div>(?=\s*<div class="gal-more">)', f'<div class="gal">{gal}</div>', body, count=1, flags=re.S)
assert k == 1

# ---------- the hand: the opening, choosing a set, and the set machine ----------
# To add a set: make its pictures (tools/hand/README.md), then add it here. The first five stand on the upper shelf.
SETS = [  # id of the work, name
    ('w06', 'פרנץ׳ לבן'), ('w13', 'פרנץ׳ אדום'), ('w02', 'אדום בוהק'), ('w05', 'פוקסיה שיש'), ('w12', 'נמר ורוד'),
    ('w11', 'פפיון ופנינים'), ('w04', 'נקודות'), ('w03', 'רוחות קטנות'), ('w07', 'שחור לבן'), ('w08', 'ניוד אפרסק'),
]
BASE = 'w04'                                             # the set that is on the hand when the page opens
SHOW = ['w11', 'w02', 'w05']                             # the sets that pass over the hand in the opening, before it comes back
MIX = [['w06', 'w08', 'w12', 'w05'], ['w13', 'w02', 'w06'], ['w04', 'w07', 'w08'], ['w11', 'w03', 'w06'], ['w04', 'w13', 'w02']]     # the machine mixes only sets that sit well together
RIBBON = [('לק ג׳ל', 'w13'), ('בניית ציפורניים', 'w04'), ('פרנץ׳', 'w11'), ('ציורים', 'w05'), ('אבנים וצ׳ארמס', 'w03'), ('מניקור', 'w06'), ('הטיפול ה־7 מתנה', 'w12')]
HAND_DIR = ROOT / 'tools/site/hand'
for n, _ in SETS:
    for k in ('on', 'up', 'one', 'th'):
        assert (ROOT / f'img/hand/{k}_{n}.webp').exists(), f'missing img/hand/{k}_{n}.webp: see tools/hand/README.md'
    assert any(n == w[0] for w in WORKS), f'{n} is on the hand but not in the gallery'
assert {BASE, *SHOW, *(w for m in MIX for w in m)} <= {n for n, _ in SETS}
meta = json.loads((ROOT / 'img/hand/meta.json').read_text()); (hW, hH), (sW, sH) = meta['canvas'], meta['sheet']; fingers = []
for f, v in meta['fingers'].items():
    x0, y0, x1, y1 = v['box']; w, h = x1 - x0, y1 - y0
    fingers.append(f'.{f}.f{{left:{x0 / hW * 100:.3f}%;top:{y0 / hH * 100:.3f}%;width:{w / hW * 100:.3f}%;height:{h / hH * 100:.3f}%}}'
                   f'.{f}.f i{{background-size:{sW / w * 100:.3f}% {sH / h * 100:.3f}%;background-position:{v["sx"] / (sW - w) * 100:.3f}% 0}}')
HAND_CSS = (HAND_DIR / 'hand.css').read_text(encoding='utf-8').replace('{{FINGERS}}', '\n'.join(fingers))
name = dict(SETS)
up = lambda f, n: f'<i class="u {f}" style="background-image:url(img/hand/up_{n}.webp)"></i>'
FINGERS = [('thumb', 'אגודל'), ('index', 'אצבע'), ('middle', 'אמה'), ('ring', 'קמיצה'), ('pinky', 'זרת')]
part = {
    'CAL': CAL,
    'HAND': f'<div class="hand"><img class="shade" src="img/hand/shade.webp" width="304" height="521" alt=""><img src="img/hand/hand.webp" width="{hW}" height="{hH}" alt="">'
            + ''.join(f'<div class="f {f}"><i style="background-image:url(img/hand/on_{BASE}.webp)"></i></div>' for f, _ in reversed(FINGERS)) + '</div>',
    'NOW': f'<div class="now"><small>על היד עכשיו</small><b>{name[BASE]}</b><button type="button" data-work="{BASE}"><img src="img/hand/th_{BASE}.webp" width="44" height="44" alt=""><span>לצילום המקורי</span></button>'
           '<a class="btn btn-rose" href="book/">לקביעת תור</a></div>',
    'TILES': ''.join(f'<button class="tile" type="button" data-set="{n}" aria-pressed="{str(n == BASE).lower()}"><span class="fan"><img src="img/hand/one_{n}.webp" width="168" height="408" alt="" loading="lazy" decoding="async">'
                     f'{up("ring", n)}{up("middle", n)}{up("index", n)}</span><b>{t}</b></button>' for n, t in SETS),
    'RIBBON': ''.join(f'<span>{t}</span><img src="img/hand/one_{n}.webp" width="17" height="41" alt="">' for t, n in RIBBON) * 4,
    'REELS': ''.join(f'<div class="reel"><div class="glass"><div class="rs"><div class="cell">{up(f, BASE)}</div></div></div><span>{t}</span></div>' for f, t in FINGERS),
    'WA_PHOTO': 'https://api.whatsapp.com/send?phone=972543439530&amp;text=' + urllib.parse.quote('היי ספיר, יש לי תמונה של עיצוב שאני רוצה'),
}
def fill(file):
    t = (HAND_DIR / file).read_text(encoding='utf-8').strip()
    for k, v in part.items(): t = t.replace('{{' + k + '}}', v)
    assert '{{' not in t, t[t.index('{{'):][:40]
    return t
# the opening takes the place of the old one; the machine comes after the gallery.
# The h1 is in opening.html: it says what and where, in the words people search for (tools/tests/check_seo.py checks it).
a, b = body.index('<section class="hero"'), body.index('<div class="wrap facts">')
body = body[:a] + fill('opening.html') + '\n\n' + body[b:]
body = sub(body, '<section class="sec lt" id="club"', fill('machine.html') + '\n\n<section class="sec lt" id="club"')
a, b = css.index('/* hero */'), css.index('/* facts */')
css = css[:a] + css[b:]
# the opening now says "hi, I'm Sapir", so the section about her has a title of its own
body = sub(body, '<h2 class="h-display" id="studio-h">היי, אני ספיר</h2>', '<h2 class="h-display" id="studio-h">נעים להכיר</h2>')
# the link to the club card, which stood in the old opening
body = sub(body, '<span>כרטיסיית מועדון לכל לקוחה</span>', '<span>כרטיסיית מועדון לכל לקוחה. <a href="#club">לכרטיסייה שלי</a></span>')
# the menus
body = sub(body, '<nav class="nav" aria-label="ניווט ראשי"><a href="#studio">', '<nav class="nav" aria-label="ניווט ראשי"><a href="#sets">סטים</a><a href="#studio">')
body = sub(body, '<ul class="mnav-links"><li><a href="#studio">', '<ul class="mnav-links"><li><a href="#sets">בחירת סט</a></li><li><a href="#studio">')
body = sub(body, '<li><a href="#gallery">עבודות</a></li>', '<li><a href="#gallery">עבודות</a></li><li><a href="#machine">מכונת הסטים</a></li>')
HAND_JS = (HAND_DIR / 'hand.js').read_text(encoding='utf-8')
for k, v in (('BASE', BASE), ('SHOW', SHOW), ('MIX', MIX)): HAND_JS = sub(HAND_JS, '{{' + k + '}}', json.dumps(v).replace('"', "'"))

# ---------- personal card link (#k...): book the next visit ----------
body = sub(body, """cta.innerHTML = `<a class="btn btn-rose" href="${WA}?text=${encodeURIComponent(full ? 'היי ספיר, הכרטיסייה שלי מלאה! אשמח לקבוע את טיפול המתנה' : 'היי ספיר, אשמח לקבוע תור')}" target="_blank" rel="noopener noreferrer">""",
           """cta.innerHTML = `<a class="btn btn-rose" href="book/${full ? '?gift=1' : ''}">""")

# ---------- studio policy: how to cancel, and the law comes first ----------
# the refund line, in the narrower wording Moshe approved on 15.11.2026 (the design file still has the sweeping one)
body = sub(body, 'לא יינתן החזר כספי מכל סיבה שהיא, מלבד ביטול שנעשה עד 24 שעות.',
           'המקדמה ודמי הביטול לא יוחזרו בביטול של פחות מ־24 שעות לפני התור.')
body = sub(body, '<span>בבקשה שמרו על התקנון</span></p></div>',
           '<span>בבקשה שמרו על התקנון</span></p></div>\n'
           f'      <p class="pol-legal">לביטול או שינוי תור כותבים לספיר <a href="{WA_CANCEL}" target="_blank" rel="noopener noreferrer">בוואטסאפ</a>. '
           'התקנון לא גורע מזכויות שמגיעות לך לפי חוק הגנת הצרכן. <a href="terms/">תנאי השימוש המלאים</a></p>')

# ---------- footer ----------
body = sub(body, '<div class="foot-links"><a href="#services">מחירון</a>', '<div class="foot-links"><a href="book/">קביעת תור</a><a href="#services">מחירון</a>')
body = sub(body, '<a class="logo" href="#top" dir="ltr">sapinails.il</a>', '<a class="logo" href="#top" dir="ltr" aria-label="sapinails.il, לראש הדף">sapinails.il</a>')
body = sub(body, '<span>© 2026 sapinails.il · כל הזכויות שמורות</span>\n  </div>',
           '<span>© 2026 sapinails.il · כל הזכויות שמורות</span>\n  </div>\n'
           '  <nav class="wrap foot-legal" aria-label="נגישות, פרטיות ותנאים"><a href="accessibility/">הצהרת נגישות</a><a href="privacy/">מדיניות פרטיות</a><a href="terms/">תנאי שימוש</a>'
           f'<a href="{WA_CANCEL}" target="_blank" rel="noopener noreferrer">ביטול או שינוי תור</a></nav>')

# ---------- keyboard and screen readers ----------
body = sub(body, '<div dir="rtl" lang="he" id="page">', '<a class="skip" href="#top">דילוג לתוכן הראשי</a>\n<div dir="rtl" lang="he" id="page">')
body = sub(body, '<main id="top">', '<main id="top" tabindex="-1">')
body = sub(body, '<div class="mnav" id="mnav" aria-hidden="true">', '<div class="mnav" id="mnav" role="dialog" aria-modal="true" aria-label="תפריט">')
body = sub(body, '</footer>\n\n</div>', '</footer>\n<div class="sr" id="live" role="status"></div>\n\n</div>')
# links that open a new window say so
html_part, script_part = body.split('<script>', 1)
html_part, n_new = re.subn(r'(<a\b[^>]*\btarget="_blank"[^>]*>)(.*?)</a>', lambda m: m.group(1) + m.group(2) + NEW_TAB + '</a>', html_part, flags=re.S)
assert n_new == 7, n_new
body = html_part + '<script>' + script_part

body = sub(body, "const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;",
           "const reduce = () => matchMedia('(prefers-reduced-motion: reduce)').matches || root.classList.contains('ax-still');")
body = sub(body, "behavior: reduce ? 'auto' : 'smooth'", "behavior: reduce() ? 'auto' : 'smooth'")

MENU_JS = r"""/* an open dialog (the menu, the photo viewer) keeps the keyboard inside it, and the page behind it is switched off */
const trapTab = (box, e) => {
  if (e.key !== 'Tab') return;
  const f = [...box.querySelectorAll('a[href],button:not([disabled])')].filter(n => n.getClientRects().length);
  if (!f.length) return;
  const first = f[0], last = f[f.length - 1], at = document.activeElement;
  if (e.shiftKey && (at === first || !box.contains(at))) { e.preventDefault(); last.focus(); }
  else if (!e.shiftKey && (at === last || !box.contains(at))) { e.preventDefault(); first.focus(); }
};
const say = msg => { const r = $('#live'); r.textContent = ''; setTimeout(() => { r.textContent = msg; }, 60); };
const setMenu = (open, refocus = true) => {
  if (open === mnav.classList.contains('open')) return;
  mnav.classList.toggle('open', open);
  menuBtn.setAttribute('aria-expanded', String(open));
  [...mnav.parentElement.children].forEach(n => { if (n !== mnav) n.inert = open; });
  document.body.style.overflow = open ? 'hidden' : '';
  if (open) $('#menuClose').focus(); else if (refocus) menuBtn.focus();
};
menuBtn.addEventListener('click', () => setMenu(true));
$('#menuClose').addEventListener('click', () => setMenu(false));
mnav.querySelectorAll('a').forEach(a => a.addEventListener('click', () => setMenu(false, false)));
mnav.addEventListener('keydown', e => trapTab(mnav, e));
addEventListener('keydown', e => { if (e.key === 'Escape' && mnav.classList.contains('open')) setMenu(false); });
const wide = matchMedia('(min-width:900px)');
if (wide.addEventListener) wide.addEventListener('change', e => { if (e.matches) setMenu(false, false); });

"""
a, b = body.index('const setMenu = open => {'), body.index('/* copy phone */')
assert 0 < a < b and 'aria-hidden' in body[a:b]
body = body[:a] + MENU_JS + body[b:]
body = sub(body, "const done = msg => { const el = document.createElement('div'); el.className = 'toast'; el.textContent = msg; document.body.appendChild(el); setTimeout(() => el.remove(), 2200); };",
           "const done = msg => { const el = document.createElement('div'); el.className = 'toast'; el.setAttribute('aria-hidden', 'true'); el.textContent = msg; document.body.appendChild(el); setTimeout(() => el.remove(), 2600); say(msg); };")

# ---------- live prices & hours, photo viewer ----------
LIVE_JS = r"""
/* prices and opening hours, live from the booking system */
const CFG = window.SAPI || {};
const DAYS = ['ראשון', 'שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת'];
const DESC = { gel: 'כולל מניקור', build: 'הארכה ועיצוב צורה', mani: 'ללא לק', remove: 'ג׳ל או בנייה' };
const escH = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
function hoursHTML(hours) {
  const groups = [];
  for (let d = 0; d < 7; d++) {
    const k = (hours[String(d)] || []).map(w => `${w.from}–${w.to}`).join(', ');
    const g = groups[groups.length - 1];
    if (g && g.k === k) g.to = d; else groups.push({ from: d, to: d, k });
  }
  return groups.map(g => `<span><span class="d">${DAYS[g.from]}${g.to > g.from ? '–' + DAYS[g.to] : ''}</span> ${g.k ? `<span dir="ltr">${escH(g.k)}</span>` : '<span>סגור</span>'}</span>`).join('');
}
function priceRows(list) {
  return list.map(s => {
    const m = /^(.*?)\s*\(([^)]*)\)\s*$/.exec(s.name || '');
    const nm = m ? m[1] : s.name, ds = DESC[s.id] || (m ? m[2] : '');
    const pr = s.price == null ? '<span class="pr soft">לפי התאמה</span>' : `<span class="pr">${Number(s.price).toLocaleString('he-IL')}₪</span>`;
    return `<div class="row"><div class="row-t"><span class="nm">${escH(nm)}</span>${ds ? `<span class="ds">${escH(ds)}</span>` : ''}</div><span class="dots" aria-hidden="true"></span>${pr}</div>`;
  }).join('');
}
/* a screen reader hears each price list as a list */
const listRoles = () => document.querySelectorAll('.rows').forEach(r => { r.setAttribute('role', 'list'); [...r.children].forEach(c => c.setAttribute('role', 'listitem')); });
listRoles();
/* the same live prices and hours in the data that search engines read (the script tag with the id "ld", made by tools/site/seo.py) */
function ldSync(services, hours) {
  const el = document.getElementById('ld');
  if (!el) return;
  try {
    const data = JSON.parse(el.textContent), shop = data['@graph'][0];
    const EN = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
    const list = (services || []).filter(s => s.price != null);
    if (list.length) {
      shop.hasOfferCatalog.itemListElement = list.map(s => {
        const m = /^(.*?)\s*\(([^)]*)\)\s*$/.exec(s.name || ''), note = DESC[s.id] || (m ? m[2] : '');
        return { '@type': 'Offer', price: Number(s.price), priceCurrency: 'ILS', url: shop.url + 'book/', itemOffered: { '@type': 'Service', name: m ? m[1] : s.name, ...(note ? { description: note } : {}) } };
      });
      const p = list.map(s => Number(s.price));
      shop.priceRange = `${Math.min(...p)}–${Math.max(...p)} ₪`;
    }
    if (hours && Object.keys(hours).length) {
      shop.openingHoursSpecification = EN.flatMap((day, d) => ((hours[String(d)] || []).length ? hours[String(d)] : [{ from: '00:00', to: '00:00' }])
        .map(w => ({ '@type': 'OpeningHoursSpecification', dayOfWeek: day, opens: w.from, closes: w.to })));
    }
    el.textContent = JSON.stringify(data);
  } catch (_) {}
}
if (CFG.url && CFG.key) {
  fetch(CFG.url + '/rest/v1/rpc/public_info', { method: 'POST', headers: { apikey: CFG.key, 'Content-Type': 'application/json' }, body: '{}' })
    .then(r => (r.ok ? r.json() : null))
    .then(info => {
      if (!info) return;
      if (Array.isArray(info.services) && info.services.length) { $('#svcRows').innerHTML = priceRows(info.services); listRoles(); }
      const h = info.settings && info.settings.hours;
      if (h && Object.keys(h).length) $('#hours').innerHTML = hoursHTML(h);
      ldSync(info.services, h);
    })
    .catch(() => {});
}

/* photo viewer */
let openWork = () => {};          /* opens the photo of one work, for the hand */
const zooms = [...document.querySelectorAll('.zoom')];
if (zooms.length) {
  const lb = document.createElement('div');
  lb.className = 'lb'; lb.hidden = true;
  lb.setAttribute('role', 'dialog'); lb.setAttribute('aria-modal', 'true'); lb.setAttribute('aria-label', 'תמונה מוגדלת');
  lb.innerHTML = '<img alt=""><p class="sr" role="status"></p><button type="button" class="lb-x" aria-label="סגירה"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>'
    + '<button type="button" class="lb-nav lb-prev" aria-label="התמונה הקודמת"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button>'
    + '<button type="button" class="lb-nav lb-next" aria-label="התמונה הבאה"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg></button>';
  document.body.appendChild(lb);
  const img = lb.querySelector('img'), status = lb.querySelector('[role="status"]');
  let cur = 0, back = null, x0 = null;
  const show = i => {
    cur = (i + zooms.length) % zooms.length;
    const b = zooms[cur];
    img.src = b.dataset.full; img.alt = b.querySelector('img').alt;
    status.textContent = `תמונה ${cur + 1} מתוך ${zooms.length}: ${img.alt}`;
  };
  const rest = on => [...document.body.children].forEach(n => { if (n !== lb && n.tagName !== 'SCRIPT') n.inert = on; });
  const open = i => { back = document.activeElement; show(i); lb.hidden = false; rest(true); document.body.style.overflow = 'hidden'; lb.querySelector('.lb-x').focus(); };
  const close = () => { lb.hidden = true; img.removeAttribute('src'); rest(false); document.body.style.overflow = ''; if (back) back.focus(); };
  zooms.forEach((b, i) => b.addEventListener('click', () => open(i)));
  openWork = id => { const i = zooms.findIndex(b => b.dataset.id === id); if (i >= 0) open(i); };
  lb.addEventListener('click', e => {
    if (e.target.closest('.lb-prev')) show(cur - 1);
    else if (e.target.closest('.lb-next')) show(cur + 1);
    else close();
  });
  lb.addEventListener('keydown', e => trapTab(lb, e));
  addEventListener('keydown', e => {
    if (lb.hidden) return;
    if (e.key === 'Escape') close();
    else if (e.key === 'ArrowLeft') show(cur + 1);
    else if (e.key === 'ArrowRight') show(cur - 1);
  });
  lb.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; }, { passive: true });
  lb.addEventListener('touchend', e => {
    if (x0 == null) return;
    const dx = e.changedTouches[0].clientX - x0; x0 = null;
    if (Math.abs(dx) > 50) { e.preventDefault(); show(dx > 0 ? cur + 1 : cur - 1); }
  });
}
"""
body = sub(body, "renderClub(!!parseToken(location.hash));", LIVE_JS + "\n" + HAND_JS + "\nrenderClub(!!parseToken(location.hash));")
body = sub(body, '<script>\n(() => {', '<script src="assets/config.js?v=1"></script>\n<script>\n(() => {')

EXTRA_CSS = """
<style>
/* public site additions: photos, live hours, photo viewer */
.ph.has-img{background:#EED3DC}
.ph.has-img::before{display:none}
.zoom{display:grid;width:100%;padding:0;border:0;border-radius:inherit;cursor:zoom-in}
.zoom img{transition:transform .35s ease}
@media (hover:hover){.zoom:hover img{transform:scale(1.03)}}
.zoom:focus-visible{outline:4px solid #fff;outline-offset:-4px}
.gal-item:has(.zoom:focus-visible){outline:3px solid var(--rose-ink);outline-offset:3px}
.hours{display:flex;flex-direction:column;gap:2px;font-weight:700}
.hours .d{display:inline-block;min-width:8.5em;font-weight:600;color:var(--ink-2)}
.hours a{color:var(--rose-ink)}
.lb{position:fixed;inset:0;z-index:80;background:rgba(36,20,28,.94);display:grid;grid-template-rows:minmax(0,1fr);place-items:center;padding:calc(56px + env(safe-area-inset-top,0px)) 12px calc(56px + env(safe-area-inset-bottom,0px))}
.lb[hidden]{display:none}
.lb img{max-width:min(94vw,900px);max-height:100%;width:auto;height:auto;border-radius:18px;box-shadow:0 30px 60px -20px rgba(0,0,0,.6)}
.lb button{position:absolute;display:grid;place-items:center;width:48px;height:48px;border-radius:50%;border:0;background:rgba(255,255,255,.14);color:#fff}
.lb button:focus-visible{outline-color:#fff}
.lb button svg{width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.lb-x{top:calc(12px + env(safe-area-inset-top,0px));left:12px}
.lb-nav{top:50%;transform:translateY(-50%)}
.lb-prev{right:10px}.lb-next{left:10px}
@media (max-width:759px){.lb-nav{top:auto;bottom:calc(12px + env(safe-area-inset-bottom,0px));transform:none}}

/* accessibility: what is hidden is really hidden, links look like links, the footer leaves room for the floating button */
main:focus{outline:none}
.hdr .logo{transition:opacity .3s,visibility 0s}
.hdr:not(.solid) .logo{visibility:hidden;transition:opacity .3s,visibility 0s .3s}
.mnav{visibility:hidden;transition:opacity .25s,transform .25s,visibility 0s .25s}
.mnav.open{visibility:visible;transition:opacity .25s,transform .25s,visibility 0s}
.phone{text-decoration:underline;text-decoration-thickness:1.5px;text-underline-offset:4px}
.ct-row .v a{color:var(--rose-ink);font-weight:700;text-underline-offset:3px}
.pol-legal{margin:0;text-align:center;font-size:15.5px;line-height:1.6;color:var(--ink-2);text-wrap:balance}
.pol-legal a{color:var(--rose-ink);font-weight:700;text-underline-offset:3px}
/* the punch card may not push its section wider than the screen */
@media (max-width:959px){.club{grid-template-columns:minmax(0,1fr)}}
@media (min-width:960px){.club{grid-template-columns:minmax(0,1.05fr) minmax(0,1fr)}}
@media (max-width:379px){.nails{gap:10px 7px}.nails .nail{width:30px;height:41px}}
.foot{padding-bottom:calc(84px + env(safe-area-inset-bottom,0px))}
.foot-legal{display:flex;flex-wrap:wrap;gap:6px 18px;margin-top:18px;padding-top:16px;border-top:1px solid var(--line);font-size:15px;color:var(--ink-2)}
.foot-legal a{font-weight:700;text-underline-offset:3px}
.fact a{color:var(--rose-ink);font-weight:700;text-underline-offset:3px}
.hero-link{color:var(--rose-ink);font-weight:700;font-size:16px;text-decoration:underline;text-underline-offset:6px;text-decoration-thickness:1.5px}
</style>
<style>
""" + HAND_CSS + "</style>"

HEAD = f"""<!doctype html>
<html lang="he" dir="rtl" data-full-site>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
{seo.head('', seo.HOME_TITLE, seo.HOME_DESC, share_title='sapinails.il 💅', share_desc='לק ג׳ל, בניית ציפורניים ומניקור בקליניקה פרטית בתל אביב. קביעת תור אונליין.')}<meta name="theme-color" content="#F7DAE2">
<link rel="icon" href="favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" href="favicon-192.png" type="image/png" sizes="192x192">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="preload" href="assets/fonts/assistant-hebrew.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="assets/fonts/frank-ruhl-libre-500-hebrew.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="assets/fonts/ms-madi-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="img/hand/hand.webp" as="image" type="image/webp" fetchpriority="high">
<link rel="preload" href="img/hand/on_{BASE}.webp" as="image" type="image/webp" fetchpriority="high">
<link rel="stylesheet" href="assets/fonts.css?v={VER}">
"""
TAIL_HEAD = f"""
<link rel="stylesheet" href="assets/site.css?v={VER}">
<script src="assets/site.js?v={VER}"></script>
</head>
<body>
"""

page = HEAD + css + EXTRA_CSS + TAIL_HEAD.replace('</head>', seo.home_ld(body) + '</head>') + body + '\n</body>\n</html>\n'
assert 'fonts.googleapis' not in page and 'fonts.gstatic' not in page
assert 'img/about-' not in page
(ROOT / 'index.html').write_text(page, encoding='utf-8')
print('wrote index.html', len(page) // 1024, 'KB')
