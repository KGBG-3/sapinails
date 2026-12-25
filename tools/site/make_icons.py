"""The site's icon, in the files that Google, Safari and phones ask for: the nail from the admin screen's icon, larger, on the site's pink.
Google shows a small round icon next to a search result. It wants a square BMP/GIF/ICO/PNG/JPG file, more than 48 pixels wide (not SVG),
and favicon.svg is neither square nor one of these. favicon.svg stays for the browser tabs that know SVG.
Run from the repository root:  python3 tools/site/make_icons.py     (needs Playwright with Chromium, and pillow)
"""
import io, pathlib
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
NAIL = 'M16 1.6C23 5.2 29.4 14.2 29.4 26.2C29.4 36.6 23.4 42.6 16 42.6C8.6 42.6 2.6 36.6 2.6 26.2C2.6 14.2 9 5.2 16 1.6Z'
SHINE = 'M8.6 14.4C6.9 19.4 6.5 25.2 7.5 31C7.8 32.5 9.5 32.3 9.4 30.8C8.9 25.2 9.5 19.8 11 15.3C11.5 13.8 9.2 12.9 8.6 14.4Z'
SPARK = 'M0 -6L1.6 -1.6L6 0L1.6 1.6L0 6L-1.6 1.6L-6 0L-1.6 -1.6Z'


def icon(size, scale, spark):
    h = size * scale; w = h * 32 / 44; x = (size - w) / 2; y = (size - h) / 2 + (size * .015 if spark else 0); k = h / 44
    star = f'<g transform="translate({x + w * 1.02:.2f} {y + h * .16:.2f}) scale({h / 70:.4f})"><path d="{SPARK}" fill="#C15075" opacity=".85"/></g>' if spark else ''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}"><defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FCEFF3"/><stop offset="1" stop-color="#F4D6E0"/></linearGradient>
<linearGradient id="n" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#DC8AA0"/><stop offset=".55" stop-color="#C15075"/><stop offset="1" stop-color="#8E2C55"/></linearGradient></defs>
<rect width="{size}" height="{size}" fill="url(#bg)"/><g transform="translate({x:.2f} {y:.2f}) scale({k:.4f})"><path d="{NAIL}" fill="url(#n)"/><path d="{SHINE}" fill="#fff" opacity=".6"/></g>{star}</svg>'''


with sync_playwright() as pw:
    b = pw.chromium.launch()
    def shot(size, scale, spark=False):
        pg = b.new_page(viewport={'width': size, 'height': size})
        pg.set_content(f'<html><body style="margin:0">{icon(size, scale, spark)}</body></html>')
        im = Image.open(io.BytesIO(pg.screenshot())).convert('RGB'); pg.close()
        return im
    shot(48, .84).save(ROOT / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)], append_images=[shot(16, .88), shot(32, .86)])
    shot(192, .8).save(ROOT / 'favicon-192.png')               # next to the result in Google
    shot(180, .62, True).save(ROOT / 'apple-touch-icon.png')   # a page added to an iPhone's home screen
    shot(512, .62, True).save(ROOT / 'icon-512.png')           # the studio's logo in the business data
    b.close()
for f in ('favicon.ico', 'favicon-192.png', 'apple-touch-icon.png', 'icon-512.png'): print(f, (ROOT / f).stat().st_size, 'bytes')
