"""The pattern of the moving ribbon under the opening: the site's own line roses, on rose. Writes img/hand/print.webp.

  python3 tools/hand/ribbon.py        needs Playwright with Chromium
"""
import cv2, numpy as np
from playwright.sync_api import sync_playwright
from photos import ROOT

s = (ROOT / 'tools/site/source.html').read_text(encoding='utf-8'); d = s[s.index('<defs>') + 6:s.index('</defs>')].replace('#C4567E', '#F2C4D2')
ITEMS = [('s3', 120, 10, .42, 62), ('s3', 285, 120, .40, 150), ('s3', 40, 205, .42, -20), ('s3', 205, 290, .40, -110), ('b1', 150, 108, .52, 160), ('b2', 300, 268, .50, -20),
         ('r1', 60, 62, .74, 8), ('r3', 226, 66, .70, -16), ('r2', 150, 196, .72, 14), ('r1', 296, 196, .62, -34), ('r3', 44, 296, .60, 24), ('b1', 232, 150, .44, 40), ('b2', 98, 140, .40, -60)]
g = ''.join(f'<use href="#{i}" transform="translate({x + dx} {y + dy}) rotate({r}) scale({k})"/>' for dx in (-300, 0, 300) for dy in (-300, 0, 300) for i, x, y, k, r in ITEMS)     # repeated past the edges, so it tiles
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 300, 'height': 300}, device_scale_factor=2)
    pg.set_content(f'<body style="margin:0;background:#B8456E;color:#B8456E"><svg width="300" height="300" viewBox="0 0 300 300" style="display:block"><defs>{d}</defs>{g}</svg>'); shot = pg.screenshot(); b.close()
out = ROOT / 'img/hand/print.webp'; cv2.imwrite(str(out), cv2.imdecode(np.frombuffer(shot, np.uint8), 1), [cv2.IMWRITE_WEBP_QUALITY, 74]); print(out, out.stat().st_size)
