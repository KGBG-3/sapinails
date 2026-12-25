"""Step 6: the pictures the site uses, in img/hand/.

  hand.webp      the hand itself; the arm fades out      shade.webp      the soft shadow behind it
  on_<set>.webp  the five nails, cut to their places     up_<set>.webp   the same nails standing upright, for the machine and the shelf on a computer
  one_<set>.webp the nail that shows the set on the shelf of a phone       th_<set>.webp   a small round of the real photo
  meta.json      where every piece goes; tools/site/build_site.py turns it into the page's styles

  python3 tools/hand/export.py w17         one new set. The places stay as they are, so nothing else changes
  python3 tools/hand/export.py --all       the hand, the shadow, and every set
"""
import json, sys
import cv2, numpy as np
from scipy.ndimage import distance_transform_edt
from photos import ROOT
from render import H, ORDER, SETS, W2, base_a, col, nail, sprite

OUT = ROOT / 'img/hand'; GAP = 6; UW, UH = 168, 408
# the nail that stands on the shelf: the one that shows the set best. Any set that is not here shows its middle finger
FACE = {'w06': 'index', 'w12': 'ring', 'w11': 'ring', 'w03': 'ring', 'w07': 'ring'}
FADE = .15                                               # the last part of the arm, where it melts into the page


def save(name, C, A, q):
    a = np.clip(A, 0, 1); c = np.clip(C, 0, 1).copy(); m = a > .02
    if not m.all(): _, (iy, ix) = distance_transform_edt(~m, return_indices=True); c = c[iy, ix]                 # colour runs under the edge, so no halo shows
    cv2.imwrite(str(OUT / name), np.dstack([np.round(c * 255), np.round(a * 255)]).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, q]); return (OUT / name).stat().st_size


def fade(a):
    y = np.arange(a.shape[0], dtype=np.float32)[:, None]; t = np.clip((a.shape[0] * .992 - y) / (a.shape[0] * FADE), 0, 1); return a * t * t * (3 - 2 * t)


def places(S):
    box = {}
    for f in ORDER:
        b = [(xx.min(), yy.min(), xx.max(), yy.max()) for yy, xx in (np.where(S[w][f][1] > .008) for w in S)]; b = np.array(b); p = 3
        box[f] = [max(0, int(b[:, 0].min()) - p), max(0, int(b[:, 1].min()) - p), min(W2, int(b[:, 2].max()) + p + 1), min(H, int(b[:, 3].max()) + p + 1)]
    meta = {'canvas': [W2, H], 'sheet': [sum(b[2] - b[0] for b in box.values()) + GAP * 4, max(b[3] - b[1] for b in box.values())], 'fingers': {}, 'up': [UW, UH]}; x = 0
    for f in ORDER: b = box[f]; meta['fingers'][f] = {'box': b, 'sx': x}; x += b[2] - b[0] + GAP
    return meta


def shadow():
    """ready made, so the browser never has to blur anything"""
    k = 5; mx, my = 170, 150; s = cv2.copyMakeBorder(base_a, my, 0, mx, mx, cv2.BORDER_CONSTANT, value=0); sw, sh = s.shape[1] // k, s.shape[0] // k
    s = cv2.resize(s, (sw, sh), interpolation=cv2.INTER_AREA); s = cv2.copyMakeBorder(s, 0, 60, 0, 0, cv2.BORDER_REPLICATE); s = cv2.GaussianBlur(s, (0, 0), 10)[:sh]
    im = np.zeros(s.shape + (4,), np.uint8); im[..., :3] = (84, 47, 143); im[..., 3] = np.clip(fade(s) * 255 * .40, 0, 255); cv2.imwrite(str(OUT / 'shade.webp'), im, [cv2.IMWRITE_WEBP_QUALITY, 70])


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True); every = '--all' in sys.argv; sets = SETS if every else sys.argv[1:]
    S = {w: {f: sprite(w, f) for f in ORDER} for w in sets}
    if every:
        print('hand', save('hand.webp', col, fade(base_a), 85)); shadow(); meta = places(S); (OUT / 'meta.json').write_text(json.dumps(meta, indent=1) + '\n')
    meta = json.loads((OUT / 'meta.json').read_text()); W, Hm = meta['sheet']
    for w in sets:
        C = np.zeros((Hm, W, 3), np.float32); A = np.zeros((Hm, W), np.float32)
        for f in ORDER:
            c, a = S[w][f]; x0, y0, x1, y1 = meta['fingers'][f]['box']; sx = meta['fingers'][f]['sx']; o = a.copy(); o[y0:y1, x0:x1] = 0
            if o.max() > .02: raise SystemExit(f'{w} {f}: this nail is longer or wider than its place. Lower its RATIO in front.py, or run export.py --all to widen the places for every set')
            C[:y1 - y0, sx:sx + x1 - x0] = c[y0:y1, x0:x1]; A[:y1 - y0, sx:sx + x1 - x0] = a[y0:y1, x0:x1]
        n = save(f'on_{w}.webp', C, A, 88); U = np.zeros((UH, UW * 5, 3), np.float32); V = np.zeros((UH, UW * 5), np.float32)
        for i, f in enumerate(ORDER):
            rgb, a, (x0, y0, x1, y1) = nail(w, f, at=(300, 794, 0, 59 * {'thumb': 1.06, 'pinky': .92}.get(f, 1.0), 0, 1.0, .47)); X0, Y0 = 300 - UW // 2, 794 - 394
            a0, a1, b0, b1 = max(x0, X0), min(x1, X0 + UW), max(y0, Y0), min(y1, Y0 + UH)
            U[b0 - Y0:b1 - Y0, i * UW + a0 - X0:i * UW + a1 - X0] = rgb[b0 - y0:b1 - y0, a0 - x0:a1 - x0]; V[b0 - Y0:b1 - Y0, i * UW + a0 - X0:i * UW + a1 - X0] = a[b0 - y0:b1 - y0, a0 - x0:a1 - x0]
        i = ORDER.index(FACE.get(w, 'middle')) * UW; ph = cv2.imread(str(ROOT / f'img/{w}-640.jpg')); k = min(ph.shape[:2]); y, x = (ph.shape[0] - k) // 2, (ph.shape[1] - k) // 2
        cv2.imwrite(str(OUT / f'th_{w}.webp'), cv2.resize(ph[y:y + k, x:x + k], (144, 144), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 82])
        print(w, 'on the hand', n, 'upright', save(f'up_{w}.webp', U, V, 88), 'one', save(f'one_{w}.webp', U[:, i:i + UW], V[:, i:i + UW], 88), 'photo', (OUT / f'th_{w}.webp').stat().st_size, flush=True)
