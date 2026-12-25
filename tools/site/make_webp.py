"""The photo files the pages show: WebP (about a third lighter than JPG), in several widths, with names that say what is in the photo.
Run from the repository root, after make_photos.py:  python3 tools/site/make_webp.py [name ...]
       With names (for example: sapir w12) only those are made; without, everything is.
A new photo first gets a name in PHOTOS, in tools/site/seo.py. The source is the largest JPG of each photo in img/, which stays there.
Also makes og/studio.jpg, the picture that WhatsApp and Google show with a link to the site.
Needs: pip install pillow
"""
import pathlib, sys
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import seo

ROOT = pathlib.Path(__file__).resolve().parents[2]
SHARE_TOP = 402    # where the 1200x630 share picture starts in img/sapir-1200.jpg: all the nails and the flowers are in it


def make(name):
    big = max(ROOT.glob(f'img/{name}-*.jpg'), key=lambda p: int(p.stem.rsplit('-', 1)[1]))
    im = Image.open(big).convert('RGB')
    line = []
    for w in seo.widths(name):
        assert w <= im.width, f'{big.name} is only {im.width} wide'
        out = im if w == im.width else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        p = ROOT / seo.photo(name, w)
        out.save(p, 'WEBP', quality=76, method=6)   # glitter and shine still look right at 76; no metadata, like the JPG
        line.append(f'{w}: {p.stat().st_size // 1024}KB')
    print(f'{name:6} {seo.PHOTOS[name]:36} ' + '  '.join(line) + f'   (JPG {big.stat().st_size // 1024}KB)')


if __name__ == '__main__':
    only = sys.argv[1:]
    for n in only or seo.PHOTOS: make(n)
    if not only or 'sapir' in only:
        im = Image.open(ROOT / 'img/sapir-1200.jpg').convert('RGB').crop((0, SHARE_TOP, 1200, SHARE_TOP + 630))
        im.save(ROOT / 'og/studio.jpg', 'JPEG', quality=82, optimize=True, progressive=True)
        print('og/studio.jpg', im.size, f"{(ROOT / 'og/studio.jpg').stat().st_size // 1024}KB")
