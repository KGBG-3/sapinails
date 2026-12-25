"""Step 5: every clean nail put on its finger as a solid, turned and lit like the finger itself.

base/hand.webp is the hand with its natural nails (an illustration made with AI, cut out and evened, transparent around it).

  python3 tools/hand/render.py w17          writes cache/on_w17.jpg (the hand) and cache/close_w17.jpg (every finger up close)
"""
import sys
import cv2, numpy as np
from front import CACHE, HW, MT, MX, RATIO, SETS, SHAPE
from photos import HERE
from shape import ALMOND, TM, Nail, width

ORDER = ['thumb', 'index', 'middle', 'ring', 'pinky']
PAD = 150                                                # room above the fingers for long nails
_b = cv2.imread(str(HERE / 'base/hand.webp'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
col, base_a = _b[..., :3], _b[..., 3]; H, W2 = base_a.shape
#                cx    cy    lean  half width  turn  length  where the finger ends along the nail
FING = {'pinky': (66, 658.5, 2.5, 39.0, -32, .97, .50), 'ring': (330, 333.5, 3.0, 49.5, -12, 1.0, .46), 'middle': (530, 200, .6, 53.5, -11, 1.0, .47),
        'index': (729, 296.5, -.4, 50.5, -12, 1.0, .47), 'thumb': (1076, 968.5, -1.2, 59.5, 43, .90, .52)}
GLOSS = {'w03': .62, 'w11': .80}                         # how strong the reflection is, where 1 hides the drawing
lin = lambda c: np.power(np.clip(c, 0, 1), 2.2)
srgb = lambda c: np.power(np.clip(c, 0, 1), 1 / 2.2)
st = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
LIGHT = np.array([-.52, .30, .80]); LIGHT /= np.linalg.norm(LIGHT)
SHC = np.array([.20, .15, .40], np.float32)              # colour of the shadow on the skin


def shade(th, v, phi, f, gloss):
    """light from the upper left, as on the hand: a soft roll into shade on the right, and one long window reflection"""
    al = th + phi; ta = np.arctan(2 * .07 * np.clip(v, 0, 1)); n = np.stack([np.sin(al) * np.cos(ta), np.sin(ta), np.cos(al) * np.cos(ta)], -1); d = np.clip(n @ LIGHT, 0, None)
    amb = .52 if f == 'thumb' else .42; D = (amb + (1 - amb) * d) / (amb + (1 - amb) * .905); g = np.rad2deg(al)

    def band(c, h, s, v0, v1, p=.42, e=3.2):
        t = np.clip((v - v0) / (v1 - v0), 0, 1); prof = np.clip(1 - (2 * t - 1) ** 2, 0, 1); return st((h * prof ** p - np.abs(g - c)) / s + .5) * st(prof * e) * (v > v0) * (v < v1)
    long = lambda c, h, s, v0, v1: st((h * np.clip((v1 - v) / (v1 - v0), 0, 1) ** .55 * np.clip((v - v0) / .13, 0, 1) ** .5 - np.abs(g - c)) / s + .5) * st((v - v0) / .06) * st((v1 - v) / .30) * (v > v0)      # narrows towards the tip and fades
    if f == 'thumb': S = .32 * band(-4, 3.0, 3.4, .16, .56) + .10 * long(-2, 9, 7, .08, .86)
    else: S = .80 * band(-25.5, 3.2, 2.0, .13, .50, .36, 2.4) + .15 * long(-24.5, 8.2, 4.2, .07, .92)
    return D, np.clip(S * gloss, 0, .95)


def nail(w, f, S=4, at=None):
    """a nail on its finger, or upright on its own when `at` says where"""
    cx, cy, le, hw, ph, k, vf = at or FING[f]; sh = SHAPE.get(w, ALMOND); N = Nail(cx, cy + (0 if at else PAD), le, hw, ph, RATIO[w] * k, sh)
    z = np.load(CACHE / f'clean/{w}_{f}.npz'); A = z['a'].astype(np.float32) / 65535; E = z['ex'].astype(np.float32) / 255
    q = N.outline(); m = 34 if E.max() > 0 else 8; x0, y0 = np.maximum(np.floor(q.min(0)).astype(int) - m, 0); x1 = min(W2, int(q[:, 0].max()) + m + 1); y1 = min(H, int(q[:, 1].max()) + m + 1)
    h, wd = (y1 - y0) * S, (x1 - x0) * S; gx, gy = np.meshgrid((np.arange(wd) + .5) / S + x0 - .5, (np.arange(h) + .5) / S + y0 - .5); P = np.stack([gx, gy], -1)
    d = P - N.c; X = d @ N.X; v = (d @ N.Y) / N.L; l, r = N.edge(np.clip(v, 0, 1)); ins = (X >= l) & (X <= r) & (v >= 0) & (v <= 1)
    aa = (X - N.shift(v)) / N.R + np.sin(N.p); th = np.arcsin(np.clip(aa, -1, 1)) - N.p; wv = width(np.clip(v, 0, 1), sh); xi = np.clip(np.sin(th) / np.sin(TM), -wv, wv)
    oL, oR = X < l, X > r; te = np.arcsin(np.clip(wv * np.sin(TM), 0, 1)); fL, fR = np.maximum(np.cos(-te + N.p), .10), np.maximum(np.cos(te + N.p), .10)
    xi = np.where(oL, -wv - (l - X) / hw / fL, np.where(oR, wv + (X - r) / hw / fR, xi))
    mx = ((xi * HW) + HW + MX - .5).astype(np.float32); my = (MT + (1 - v) * (A.shape[0] - MT - 24) - .5).astype(np.float32)
    c = cv2.remap(A, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); e = cv2.remap(E, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0); e = e * ((v > -.02) & (v < 1.02))
    D, G = shade(th, v, N.p, 'index' if at else f, GLOSS.get(w, 1.0)); raised = np.clip(e, 0, 1); D = np.where(ins, D, 1.0) * (1 - raised * .75) + raised * .75; G = np.where(ins, G, 0) * (1 - raised)
    # where the nail lies in the skin fold, the fold darkens its rim a little
    di = cv2.distanceTransform(ins.astype(np.uint8), cv2.DIST_L2, 5) / S; low = (.45 if at else 1) * (1 - st((v - vf + .08) / .16))
    occ = np.where(ins, 1 - low * (1 - raised) * (.34 * np.exp(-(di / 2.1) ** 2) + .12 * np.exp(-(di / 8.) ** 2)), 1); rim = np.where(ins, 1 - (1 - low) * (1 - raised) * .15 * np.exp(-(di / 1.6) ** 2), 1)
    o = lin(c) * np.power((D * rim)[..., None], np.array([1.06, 1.10, .96])) * np.power(occ[..., None], np.array([1.18, 1.18, .80])); o = o * (1 - G[..., None]) + G[..., None]; al = np.maximum(ins.astype(np.float32), raised)
    pm = np.dstack([o * al[..., None], al]).astype(np.float32); pm = cv2.resize(pm, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA); a = pm[..., 3]; rgb = srgb(pm[..., :3] / np.maximum(a, 1e-4)[..., None])
    if at: return rgb, a, (x0, y0, x1, y1)
    RGB = np.zeros((H, W2, 3), np.float32); AL = np.zeros((H, W2), np.float32); RGB[y0:y1, x0:x1] = rgb; AL[y0:y1, x0:x1] = a
    # soft shadow the nail drops on the fingertip, stronger where it leaves the finger
    vv = np.zeros((H, W2), np.float32); vv[y0:y1, x0:x1] = cv2.resize(v.astype(np.float32), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    s = cv2.GaussianBlur(np.roll(AL, (3, 4), (0, 1)), (0, 0), 4.2); s = np.clip(s - AL, 0, 1) * (.16 + .44 * st((vv - .18) / .34)) * np.clip(base_a, 0, 1) * (AL < .999); return RGB, AL, s


def sprite(w, f):
    rgb, a, sh = nail(w, f); A = a + sh * (1 - a); return (rgb * a[..., None] + SHC * (sh * (1 - a))[..., None]) / np.maximum(A, 1e-4)[..., None], A


def over(bg, C, A): return bg * (1 - A[..., None]) + C * A[..., None]


if __name__ == '__main__':
    base = over(np.ones((H, W2, 3), np.float32) * np.array([226, 218, 247], np.float32) / 255, col, base_a)
    B = {'pinky': (0, 400, 190, 870), 'ring': (235, 0, 455, 530), 'middle': (420, 0, 660, 400), 'index': (630, 60, 860, 500), 'thumb': (900, 740, 1170, 1170)}; h = 760
    for w in sys.argv[1:] or SETS:
        im = base.copy()
        for f in ORDER: im = over(im, *sprite(w, f))
        im = np.round(np.clip(im, 0, 1) * 255).astype(np.uint8); cv2.imwrite(str(CACHE / f'on_{w}.jpg'), im[:1500], [cv2.IMWRITE_JPEG_QUALITY, 92])
        r = np.hstack([cv2.resize(im[y0:y1, x0:x1], (int((x1 - x0) * h / (y1 - y0)), h), interpolation=cv2.INTER_CUBIC) for x0, y0, x1, y1 in (B[f] for f in ('pinky', 'ring', 'middle', 'index', 'thumb'))])
        cv2.imwrite(str(CACHE / f'close_{w}.jpg'), r, [cv2.IMWRITE_JPEG_QUALITY, 92]); print(CACHE / f'on_{w}.jpg', CACHE / f'close_{w}.jpg', flush=True)
