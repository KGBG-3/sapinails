"""What search engines read on the site, in one place: names, titles, photo names, and the business data (JSON-LD).

Used by build_site.py (home page), build_pages.py (information pages), make_webp.py (photo files) and
build_seo.py (robots.txt, sitemap.xml, 404.html). The booking page (book/index.html) is edited by hand,
and tools/tests/check_seo.py checks that it says the same things.
"""
import html, json, re

SITE = 'https://sapinails.co.il'
NAME = 'sapinails.il'
OTHER_NAMES = ['SapiNails', 'הסטודיו של ספיר']
PHONE = '+972543439530'
INSTAGRAM = 'https://www.instagram.com/sapinails.il/'

# The line Google shows as the result's title, and the text under it.
HOME_TITLE = 'לק ג׳ל, מניקור ובניית ציפורניים בתל אביב | sapinails.il'
HOME_DESC = ('לק ג׳ל, בנייה בג׳ל, מניקור ועיצוב ציפורניים אצל ספיר, בקליניקה פרטית בתל אביב. '
             'לקוחה אחת בכל פעם, מחירון ברור, תמונות של עבודות וקביעת תור אונליין.')

# The picture that WhatsApp, Facebook and Google show with a link to the site (made by make_webp.py from img/sapir-1200.jpg).
SHARE_IMAGE = f'{SITE}/og/studio.jpg?v=1'
SHARE_ALT = 'הידיים של ספיר: ציפורניים ארוכות בלבן חלבי עם פפיונים קטנים ופנינים'

# A photo's file name is one of the things Google Images goes by, so it says what is in the photo.
# w16 -> img/w16-baby-pink-nails-glitter-tips-1080.webp   (the short name first, so the page's script finds a photo by it)
PHOTOS = {
    'sapir': 'milky-white-nails-bows',
    'w01': 'long-milky-white-nails',
    'w02': 'red-gel-nails',
    'w03': 'pastel-ghost-nails-glitter',
    'w04': 'nude-nails-black-white-dots',
    'w05': 'fuchsia-marble-french-nails',
    'w06': 'white-french-nails',
    'w07': 'cream-nails-black-animal-print',
    'w08': 'peach-nude-nails',
    'w09': 'soft-pink-french-nails',
    'w10': 'long-stiletto-nails-milky-butter',
    'w11': 'milky-white-nails-bow-pearls',
    'w12': 'pink-nails-leopard-print',
    'w13': 'red-french-nails',
    'w14': 'burgundy-nails-dots',
    'w15': 'nude-nails-glitter-tips',
    'w16': 'baby-pink-nails-glitter-tips',
}
SIZES = {'sapir': (480, 720, 1200)}   # the widths of each photo's files
WORK_SIZES = (360, 640, 1080)


def widths(name):
    return SIZES.get(name, WORK_SIZES)


def photo(name, width=None):
    """The address of a photo file, from the site's root. Without a width: the largest."""
    w = width or widths(name)[-1]
    if w not in widths(name): raise SystemExit(f'{name}: no file {w} wide, only {widths(name)}')
    return f'img/{name}-{PHOTOS[name]}-{w}.webp'


def srcset(name):
    return ', '.join(f'{photo(name, w)} {w}w' for w in widths(name))


def head(path, title, desc, share_title=None, share_desc=None, noindex=False):
    """The head tags every public page has. path: '' for the home page, 'privacy/' and so on."""
    t, d = html.escape(title), html.escape(desc)
    url = f'{SITE}/{path}'
    robots = 'noindex' if noindex else 'index, follow, max-image-preview:large, max-snippet:-1'
    return f"""<title>{t}</title>
<meta name="description" content="{d}">
<meta name="robots" content="{robots}">
""" + ('' if noindex else f"""<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{NAME}">
<meta property="og:locale" content="he_IL">
<meta property="og:title" content="{html.escape(share_title or title)}">
<meta property="og:description" content="{html.escape(share_desc or desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SHARE_IMAGE}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{SHARE_ALT}">
<meta name="twitter:card" content="summary_large_image">
""")


# ---------- the business, for search engines ----------
# Opening hours as Sapir set them in the admin screen (read on the live site on 26.12.2026). On the page itself the hours and
# the treatments come live from the booking system, and the page's script puts the live ones here too (ldSync in build_site.py).
HOURS = {'0': [('16:00', '20:00')], '1': [('14:00', '20:00')], '2': [('16:00', '20:00')], '3': [('16:00', '20:00')], '4': [('16:00', '20:00')], '5': [], '6': []}
DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']


def hours_ld(hours):
    out = []
    for d, wins in hours.items():
        for a, b in wins or [('00:00', '00:00')]:   # 00:00-00:00 is how a closed day is written
            out.append({'@type': 'OpeningHoursSpecification', 'dayOfWeek': DAYS[int(d)], 'opens': a, 'closes': b})
    return out


def offers_ld(rows):
    return [{'@type': 'Offer', 'price': price, 'priceCurrency': 'ILS', 'url': f'{SITE}/book/',
             'itemOffered': {'@type': 'Service', 'name': name, **({'description': desc} if desc else {})}} for name, desc, price in rows]


def treatments(page):
    """The treatments and prices written on the home page: [(name, note, price)]."""
    block = re.search(r'<div class="rows" id="svcRows">(.*?)</div></div>\s*</div>', page, re.S).group(1)
    rows = re.findall(r'<span class="nm">(.*?)</span>(?:<span class="ds">(.*?)</span>)?</div>.*?<span class="pr">(\d+)₪', block, re.S)
    assert len(rows) >= 3, rows
    return [(html.unescape(n), html.unescape(d), int(p)) for n, d, p in rows]


def gallery(page):
    """The work photos on the home page: [(address of the large file, description)]."""
    works = [(m.group(2), html.unescape(m.group(1))) for m in
             re.finditer(r'<button type="button" class="ph has-img zoom"[^>]*aria-label="הגדלה: ([^"]*)"><img src="([^"]*)"', page)]
    if len(works) < 10: raise SystemExit(f'seo.gallery found {len(works)} work photos on the home page: the markup of the gallery changed, update the pattern')
    return works


def home_ld(page):
    rows = treatments(page)
    works = gallery(page)
    prices = [p for *_, p in rows]
    studio, home = f'{SITE}/#studio', f'{SITE}/'
    graph = [
        {
            '@type': 'NailSalon', '@id': studio, 'name': NAME, 'alternateName': OTHER_NAMES,
            'description': 'קליניקה פרטית לציפורניים בתל אביב: לק ג׳ל, בניית ציפורניים בג׳ל, מניקור ועיצובים. לקוחה אחת בכל פעם, בתיאום מראש.',
            'url': home, 'telephone': PHONE, 'logo': f'{SITE}/icon-512.png',
            'image': [f'{SITE}/{photo("sapir")}'] + [f'{SITE}/{src}' for src, _ in works[:3]],
            'priceRange': f'{min(prices)}–{max(prices)} ₪', 'currenciesAccepted': 'ILS', 'paymentAccepted': 'מזומן, ביט, פייבוקס',
            'address': {'@type': 'PostalAddress', 'addressLocality': 'תל אביב-יפו', 'addressRegion': 'מחוז תל אביב', 'addressCountry': 'IL'},
            'areaServed': {'@type': 'City', 'name': 'תל אביב-יפו'},
            'openingHoursSpecification': hours_ld(HOURS),
            'founder': {'@type': 'Person', 'name': 'ספיר', 'jobTitle': 'טכנאית ציפורניים'},
            'sameAs': [INSTAGRAM],
            'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': 'מחירון', 'itemListElement': offers_ld(rows)},
            'potentialAction': {'@type': 'ReserveAction', 'name': 'קביעת תור', 'target': {'@type': 'EntryPoint', 'urlTemplate': f'{SITE}/book/',
                                'actionPlatform': ['https://schema.org/DesktopWebPlatform', 'https://schema.org/MobileWebPlatform']}},
        },
        {'@type': 'WebSite', '@id': f'{SITE}/#website', 'url': home, 'name': NAME, 'alternateName': OTHER_NAMES, 'inLanguage': 'he', 'publisher': {'@id': studio}},
        {'@type': 'WebPage', '@id': f'{SITE}/#page', 'url': home, 'name': HOME_TITLE, 'description': HOME_DESC, 'inLanguage': 'he',
         'isPartOf': {'@id': f'{SITE}/#website'}, 'about': {'@id': studio}, 'primaryImageOfPage': {'@type': 'ImageObject', 'url': f'{SITE}/{photo("sapir")}'}},
        {'@type': 'ImageGallery', '@id': f'{SITE}/#gallery', 'name': 'עבודות של ספיר: לק ג׳ל, בנייה ועיצוב ציפורניים', 'url': f'{SITE}/#gallery', 'about': {'@id': studio},
         'image': [{'@type': 'ImageObject', 'contentUrl': f'{SITE}/{src}', 'name': alt, 'creditText': NAME} for src, alt in works]},
    ]
    return ld_tag({'@context': 'https://schema.org', '@graph': graph}, 'ld')


def crumbs_ld(name, path):
    """Home > this page, for an inner page."""
    return ld_tag({'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'דף הבית', 'item': f'{SITE}/'},
        {'@type': 'ListItem', 'position': 2, 'name': name, 'item': f'{SITE}/{path}'}]})


def ld_tag(data, id_=None):
    text = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return f'<script type="application/ld+json"{f" id={chr(34)}{id_}{chr(34)}" if id_ else ""}>{text}</script>\n'
