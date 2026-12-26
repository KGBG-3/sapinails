#!/usr/bin/env python3
"""Build the public home page (index.html).

  page/sections.html, page/page.css    the page itself: every section, and one style sheet for all of them
  hand/opening.html, hand/machine.html, hand/hand.css, hand/hand.js
                                       the hand with the nails that change: the opening, choosing a set, the set machine.
                                       Its pictures are made by tools/hand/
  source.html                          the first design, made as a page in Claude. Only its roses, header, menu and the
                                       script of the club card are still taken from it
  seo.py                               what search engines read: title, description, photo names, business data
  this file                            the lists (works, sets, prices, ribbon) and the live parts: prices and opening hours
                                       from the booking system, the photo viewer, the keyboard work

Run from the repository root:  python3 tools/site/build_site.py   and then  python3 tools/site/build_seo.py
"""
import json, pathlib, re, sys, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import seo

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
read = lambda f: (HERE / f).read_text(encoding='utf-8')
WA = 'https://wa.me/972543439530'
wa_text = lambda t: 'https://api.whatsapp.com/send?phone=972543439530&amp;text=' + urllib.parse.quote(t)
WA_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 11.6a8 8 0 0 1-11.7 7.1L4 20l1.3-4A8 8 0 1 1 20 11.6Z"/><path d="M9 10.5h6M9 13.5h4"/></svg>'
IG_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="3.5" width="17" height="17" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17" cy="7" r=".6" fill="currentColor"/></svg>'
NEW_TAB = '<span class="ax-sr"> (נפתח בחלון חדש)</span>'
VER = '1'   # for assets/fonts.css, site.css, site.js


src = read('source.html')
# the brush marks behind the titles of the price list and the rules, each with its own shape
MARKS = {re.sub(r'<[^>]+>', '', t): svg for svg, t in re.findall(r'class="mark-h"[^>]*>(<svg class="mk".*?</svg>)<span>(.*?)</span>', src, re.S)}
mark = lambda t: MARKS[re.sub(r'<[^>]+>', '', t)] + f'<span>{t}</span>'


def sub(text, old, new, count=1):
    n = text.count(old)
    if n != count:
        raise SystemExit(f'expected {count} match(es), found {n}: {old[:90]!r}')
    return text.replace(old, new)


# ---------- the works in the gallery ----------
# The special designs come first, and two of them are large. All the others are equal squares.
# Tile sizes: l = two squares by two, m = one square. A phone has two squares in a row, a computer four, and the link to Instagram
# takes two on a computer. The rows come out full on both only in this pattern: l mmmmmm l and then m, with 14 m in all.
# Check it again when adding or moving a work.
WORKS = [  # photo, tile size, width x height of the 640 file, what stays in view in a square, description
    # The description is what Google Images and screen readers get: say it is nails, then the colour and the design that are really in the photo.
    ('w16', 'l', 640, 800, '', 'ציפורניים בוורוד בהיר עם קצוות נצנצים ברוז גולד, בין פפיונים מסאטן'),
    ('w14', 'm', 640, 800, '50% 75%', 'ציפורניים בבורדו עם מסגרת של נקודות בהירות'),
    ('w12', 'm', 640, 853, '', 'ציפורניים בוורוד עז, עם דוגמת נמר על שתיים מהן'),
    ('w11', 'm', 640, 640, '', 'ציפורניים בלבן חלבי עם פפיון קטן ופנינים'),
    ('w07', 'm', 640, 853, '50% 40%', 'ציפורניים בלבן שמנת עם דוגמת חיה בשחור'),
    ('w04', 'm', 640, 640, '', 'ציפורניים בניוד עם נקודות לבנות על שחור'),
    ('w05', 'm', 640, 640, '', 'ציפורניים בוורוד פוקסיה: עיצוב שיש ופרנץ׳ צבעוני'),
    ('w03', 'l', 640, 853, '', 'ציפורניים בעיצוב פסטל עם רוחות קטנות ונצנצים'),
    ('w15', 'm', 640, 800, '50% 40%', 'ציפורניים בניוד עם קצוות נצנצים'),
    ('w13', 'm', 640, 853, '50% 60%', 'ציפורניים עם פרנץ׳ אדום על בסיס ניוד'),
    ('w02', 'm', 640, 640, '', 'לק ג׳ל אדום בוהק, ציפורניים מחודדות'),
    ('w06', 'm', 640, 853, '', 'ציפורניים עם פרנץ׳ לבן על בסיס ורוד'),
    ('w01', 'm', 640, 640, '', 'ציפורניים ארוכות בלבן חלבי עם קצוות לבנים ואבנים קטנות'),
    ('w08', 'm', 640, 800, '', 'ציפורניים בניוד אפרסק טבעי'),
    ('w10', 'm', 640, 800, '50% 10%', 'ציפורני סטילטו ארוכות בלבן חלבי ובצהוב חמאה'),
    ('w09', 'm', 640, 853, '50% 45%', 'ציפורניים עם פרנץ׳ עדין על בסיס ורוד'),
]
SIZES = {  # how wide each tile is on the screen, so the phone picks the right file
    'l': '(min-width:1120px) 512px, (min-width:760px) 46vw, calc(100vw - 44px)',
    'm': '(min-width:1120px) 248px, (min-width:760px) 23vw, 45vw',
}
for n, *_ in WORKS:
    for w in seo.widths(n):
        assert (ROOT / seo.photo(n, w)).exists(), f'missing {seo.photo(n, w)}: run make_webp.py'
GALLERY = ''.join(
    f'<figure class="gal-item g-{t}"><button type="button" class="ph has-img zoom" data-id="{n}" data-full="{seo.photo(n)}" aria-label="הגדלה: {alt}">'
    f'<img src="{seo.photo(n)}" srcset="{seo.srcset(n)}" sizes="{SIZES[t]}" width="{w}" height="{h}" alt="{alt}" loading="lazy" decoding="async"'
    + (f' style="object-position:{pos}"' if pos else '') + '></button></figure>'
    for n, t, w, h, pos, alt in WORKS)
ABOUT_ALT = 'הידיים של ספיר: ציפורניים ארוכות בלבן חלבי עם פפיונים קטנים, ליד פרחים סגולים'
ABOUT_PHOTO = (f'<img src="{seo.photo("sapir")}" srcset="{seo.srcset("sapir")}" sizes="(min-width:1120px) 565px, (min-width:900px) 52vw, calc(100vw - 44px)" '
               f'width="720" height="900" alt="{ABOUT_ALT}" loading="lazy" decoding="async">')

# ---------- prices ----------
# The treatments come live from the booking system (priceRows below); these show until it answers, and search engines read them.
TREATMENTS = [('לק ג׳ל', 'כולל מניקור', '130₪'), ('בנייה בג׳ל', 'הארכה ועיצוב צורה', '200₪'), ('מניקור', 'ללא לק', '60₪'), ('הסרה בלבד', 'ג׳ל או בנייה', '50₪')]
EXTRAS = [('פרנץ׳', '', '10₪'), ('ציורים, אבנים וצ׳ארמס', '', 'מחיר ייקבע לפי הדוגמא'),
          ('השלמת ציפורן', 'השלמה מעל 4 ציפורניים תחושב כמחיר בנייה חדשה', '10₪ <small>לציפורן</small>'), ('הסרת עבודה ממקום אחר', '', '30₪')]
DOTS = '<span class="dots" aria-hidden="true"></span>'
def rows(items):
    """name, a word beside it, dots, price. A long remark goes on a line of its own; a price in words is a soft one"""
    out = ''
    for n, d, p in items:
        far = len(d) > 24
        r = (f'<div class="row{"" if p[0].isdigit() else " soft"}"><div class="row-t"><span class="nm">{n}</span>' + (f'<span class="ds">{d}</span>' if d and not far else '')
             + f'</div>{DOTS}<span class="pr{"" if p[0].isdigit() else " soft"}">{p}</span></div>')
        out += f'<div class="row-g">{r}<p class="row-note">{d}</p></div>' if far else r
    return out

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
for n, _ in SETS:
    for k in ('on', 'up', 'one'):
        assert (ROOT / f'img/hand/{k}_{n}.webp').exists(), f'missing img/hand/{k}_{n}.webp: see tools/hand/README.md'
    assert any(n == w[0] for w in WORKS), f'{n} is on the hand but not in the gallery'
assert {BASE, *SHOW, *(w for m in MIX for w in m)} <= {n for n, _ in SETS}
meta = json.loads((ROOT / 'img/hand/meta.json').read_text()); (hW, hH), (sW, sH) = meta['canvas'], meta['sheet']; fingers = []
for f, v in meta['fingers'].items():
    x0, y0, x1, y1 = v['box']; w, h = x1 - x0, y1 - y0
    fingers.append(f'.{f}.f{{left:{x0 / hW * 100:.3f}%;top:{y0 / hH * 100:.3f}%;width:{w / hW * 100:.3f}%;height:{h / hH * 100:.3f}%}}'
                   f'.{f}.f i{{background-size:{sW / w * 100:.3f}% {sH / h * 100:.3f}%;background-position:{v["sx"] / (sW - w) * 100:.3f}% 0}}')
HAND_CSS = read('hand/hand.css').replace('{{FINGERS}}', '\n'.join(fingers))
name = dict(SETS)
up = lambda f, n: f'<i class="u {f}" style="background-image:url(img/hand/up_{n}.webp)"></i>'
FINGERS = [('thumb', 'אגודל'), ('index', 'אצבע'), ('middle', 'אמה'), ('ring', 'קמיצה'), ('pinky', 'זרת')]

# ---------- fill the templates ----------
part = {
    'HAND': f'<div class="hand"><img class="shade" src="img/hand/shade.webp" width="304" height="521" alt=""><img src="img/hand/hand.webp" width="{hW}" height="{hH}" alt="">'
            + ''.join(f'<div class="f {f}"><i style="background-image:url(img/hand/on_{BASE}.webp)"></i></div>' for f, _ in reversed(FINGERS)) + '</div>',
    'NOW': f'<div class="now"><small>על היד עכשיו</small><b>{name[BASE]}</b><button type="button" class="link" data-work="{BASE}">לצילום המקורי</button>'
           '<a class="btn btn-rose" href="book/">לקביעת תור</a></div>',
    'TILES': ''.join(f'<button class="tile" type="button" data-set="{n}" aria-pressed="{str(n == BASE).lower()}"><span class="fan"><img src="img/hand/one_{n}.webp" width="168" height="408" alt="" loading="lazy" decoding="async">'
                     f'{up("ring", n)}{up("middle", n)}{up("index", n)}</span><b>{t}</b></button>' for n, t in SETS),
    'RIBBON': ''.join(f'<span>{t}</span><img src="img/hand/one_{n}.webp" width="13" height="32" alt="">' for t, n in RIBBON) * 4,
    'REELS': ''.join(f'<div class="reel"><div class="glass"><div class="rs"><div class="cell">{up(f, BASE)}</div></div></div><span>{t}</span></div>' for f, t in FINGERS),
    'ABOUT_PHOTO': ABOUT_PHOTO, 'TREATMENTS': rows(TREATMENTS), 'EXTRAS': rows(EXTRAS), 'GALLERY': GALLERY,
    'WA': WA, 'WA_ICON': WA_ICON, 'IG': IG_ICON,
    'WA_CANCEL': wa_text('היי ספיר, אשמח לבטל או לשנות תור'), 'WA_PHOTO': wa_text('היי ספיר, יש לי תמונה של עיצוב שאני רוצה'),
}
def fill(file):
    t = re.sub(r'\{\{MARK (.*?)\}\}', lambda m: mark(m[1]), read(file).strip())
    for k, v in part.items(): t = t.replace('{{' + k + '}}', v)
    assert '{{' not in t, t[t.index('{{'):][:40]
    return t
part['OPENING'], part['MACHINE'] = fill('hand/opening.html'), fill('hand/machine.html')

# ---------- the header, the menu and the script come from the first design ----------
body = src[src.index('<svg class="defs"'):].rstrip()
a, b = body.index('<section class="hero"'), body.index('</footer>') + len('</footer>')
# the h1 is in opening.html: it says what and where, in the words people search for (tools/tests/check_seo.py checks it)
body = body[:a] + fill('page/sections.html') + body[b:]
body = re.sub(r'<svg class="ro" [^>]*><use href="#s5"></use></svg>\s*', '', body, count=1)                     # one rose in the menu, like everywhere
body = sub(body, ' style="--s:260px;--m:200px;right:-70px;bottom:-60px;transform:rotate(-8deg)"', '')
body, k = re.subn(r'<a class="btn btn-rose( hdr-cta)?" href="https://wa\.me/[^"]*" target="_blank" rel="noopener noreferrer">.*?</a>',
                  lambda m: f'<a class="btn btn-rose{m[1] or ""}" href="book/">לקביעת תור</a>', body, flags=re.S)
assert k == 2, k
body = sub(body, '<nav class="nav" aria-label="ניווט ראשי"><a href="#studio">', '<nav class="nav" aria-label="ניווט ראשי"><a href="#sets">סטים</a><a href="#studio">')
body = sub(body, '<ul class="mnav-links"><li><a href="#studio">', '<ul class="mnav-links"><li><a href="#sets">בחירת סט</a></li><li><a href="#studio">')
body = sub(body, '<li><a href="#gallery">עבודות</a></li>', '<li><a href="#gallery">עבודות</a></li><li><a href="#machine">מכונת הסטים</a></li>')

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

# ---------- the script of the first design: what changed in it since ----------
body = sub(body, "const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;",
           "const reduce = () => matchMedia('(prefers-reduced-motion: reduce)').matches || root.classList.contains('ax-still');")
body = sub(body, "behavior: reduce ? 'auto' : 'smooth'", "behavior: reduce() ? 'auto' : 'smooth'")
# a personal card link (#k...): book the next visit
body = sub(body, """cta.innerHTML = `<a class="btn btn-rose" href="${WA}?text=${encodeURIComponent(full ? 'היי ספיר, הכרטיסייה שלי מלאה! אשמח לקבוע את טיפול המתנה' : 'היי ספיר, אשמח לקבוע תור')}" target="_blank" rel="noopener noreferrer">""",
           """cta.innerHTML = `<a class="btn btn-rose" href="book/${full ? '?gift=1' : ''}">""")
# the first step already says that the link to the card comes on WhatsApp
body = sub(body, "cta.innerHTML = '<p>הלינק לכרטיסייה האישית שלך נשלח בוואטסאפ אחרי כל טיפול.</p>';", "cta.innerHTML = '';")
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
HAND_JS = read('hand/hand.js')
for k, v in (('BASE', BASE), ('SHOW', SHOW), ('MIX', MIX)): HAND_JS = sub(HAND_JS, '{{' + k + '}}', json.dumps(v).replace('"', "'"))
body = sub(body, "renderClub(!!parseToken(location.hash));", LIVE_JS + "\n" + HAND_JS + "\nrenderClub(!!parseToken(location.hash));")
body = sub(body, '<script>\n(() => {', '<script src="assets/config.js?v=1"></script>\n<script>\n(() => {')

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

css = '<style>\n' + read('page/page.css') + HAND_CSS + '</style>'
page = HEAD + css + TAIL_HEAD.replace('</head>', seo.home_ld(body) + '</head>') + body + '\n</body>\n</html>\n'
assert 'fonts.googleapis' not in page and 'fonts.gstatic' not in page
(ROOT / 'index.html').write_text(page, encoding='utf-8')
print('wrote index.html', len(page) // 1024, 'KB')
