"""Step 3: every nail straightened to a symmetric front view (tip up), whatever angle it was photographed from.

  python3 tools/hand/front.py w17                 writes cache/front_w17.jpg
  python3 tools/hand/front.py look w17:ring ...   the same with a ruler, to read places for a repair
"""
import sys
import cv2, numpy as np
import photos as P
from photos import CACHE, FOUR
from shape import ALMOND, OVAL, SOFT, width

SHAPE = {'w04': OVAL, 'w07': OVAL, 'w08': SOFT}          # the others are almond
RATIO = {'w06': 2.62, 'w13': 2.55, 'w02': 2.68, 'w05': 2.62, 'w12': 2.68, 'w04': 2.28, 'w11': 2.76, 'w03': 2.68, 'w07': 2.24, 'w08': 2.36}     # length to full width
SETS = list(RATIO)
ORDER = ['pinky', 'ring', 'middle', 'index', 'thumb']
HW, MX, MT, MB = 150, 70, 24, 24                         # half width, side margin, margins at the tip and the cuticle


def grid(w):
    L = int(round(2 * HW * RATIO[w])); yy, xx = np.mgrid[0:L + MT + MB, 0:2 * (HW + MX)]; return (xx + .5 - HW - MX) / HW, 1 - (yy + .5 - MT) / L, L


def arc(p): return np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]


def sides(p):
    """both sides of a photo nail from the middle of the cuticle to the tip, by equal shares of their length"""
    p = np.asarray(p, float); k = np.argmax(p[:, 1]); p = np.roll(p, -k, axis=0); q = np.vstack([p, p[:1]]); d = arc(q); n = d[-1]
    at = lambda s: np.stack([np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])], -1)
    t = np.linspace(0, 1, 600); a = at(n / 2 * (1 - t)); b = at(n / 2 * (1 + t))
    return (a, b) if a[:, 0].mean() < b[:, 0].mean() else (b, a)


def chart(w, p):
    """front view -> photo crop"""
    xi, v, L = grid(w); vv = np.clip(v, 0, 1); sh = SHAPE.get(w, ALMOND); t = np.linspace(0, 1, 2000); e = np.stack([width(t, sh) * HW, t * L], 1); s = arc(e); s /= s[-1]
    S = np.interp(vv, t, s); l, r = sides(p); T = np.linspace(0, 1, 600); g = lambda a: np.stack([np.interp(S, T, a[:, 0]), np.interp(S, T, a[:, 1])], -1)
    A, B = g(l), g(r); mid = (A + B) / 2; half = (B - A) / 2; W = width(vv, sh); hs = np.hypot(*(r - l).T).max() / 2
    u = xi / np.maximum(W, 1e-3); ui = np.clip(u, -1, 1); n = np.hypot(half[..., 0], half[..., 1])[..., None]; di = half / np.maximum(n, 1e-6)
    out = (np.abs(xi) - W) * np.sign(xi) * (np.abs(u) > 1)
    return mid + ui[..., None] * half + out[..., None] * hs * di, np.abs(xi) <= W


def front(w, f, shrink=3.0):
    """colour, what is nail, and what sticks out past it"""
    z = np.load(CACHE / f'up/{w}_{f}.npz'); _, _, p, e = P.src(w, f); q, ins = chart(w, P.shrink(p, shrink))
    Mi = cv2.invertAffineTransform(z['M']); m = (q @ Mi[:, :2].T + Mi[:, 2]).astype(np.float32)
    c = cv2.remap(P.tone(z['im'], w).astype(np.float32), m[..., 0], m[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); ex = np.zeros(c.shape[:2], np.float32)
    if e:
        K = 2; mk = np.zeros((P.CH * K, P.CW * K), np.uint8)
        if 'poly' in e: cv2.fillPoly(mk, [np.round(np.array(e['poly'], float) * K * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        for x, y, r in e.get('circ', []): cv2.circle(mk, (int(x * K * 16), int(y * K * 16)), int((r - 1) * K * 16), 255, -1, cv2.LINE_AA, 4)
        ex = cv2.remap(mk.astype(np.float32) / 255, (q[..., 0] * K).astype(np.float32), (q[..., 1] * K).astype(np.float32), cv2.INTER_LINEAR)
    return np.clip(c, 0, 1), ins, ex


def picture(w, f, k=1, ruler=False):
    c, ins, ex = front(w, f); a = np.maximum(ins.astype(np.float32), ex)[..., None]; im = np.round((c * a + (1 - a) * .93) * 255).astype(np.uint8)
    if k > 1: im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    if ruler:
        for x in range(0, im.shape[1], 50 * k): cv2.putText(im, str(x // k), (x + 2, 12), 0, .42, (90, 90, 90), 1); cv2.line(im, (x, 0), (x, 8), (90, 90, 90), 1)
        for y in range(0, im.shape[0], 50 * k): cv2.putText(im, str(y // k), (2, y + 5), 0, .42, (90, 90, 90), 1); cv2.line(im, (30, y), (40, y), (90, 90, 90), 1)
    return im


def row(ims):
    h = max(i.shape[0] for i in ims); return np.hstack([cv2.copyMakeBorder(i, h - i.shape[0], 0, 0, 0, cv2.BORDER_CONSTANT, value=(237,) * 3) for i in ims])


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'look':
        cv2.imwrite(str(CACHE / 'look.jpg'), row([picture(*x.split(':'), 2, True) for x in a[1:]]), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(CACHE / 'look.jpg')
    else:
        for w in a or SETS:
            cv2.imwrite(str(CACHE / f'front_{w}.jpg'), row([picture(w, f) for f in FOUR if (CACHE / f'up/{w}_{f}.npz').exists()]), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(CACHE / f'front_{w}.jpg')
