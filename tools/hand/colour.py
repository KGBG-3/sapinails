"""Step 4: the clean colour of every nail, taken from its straightened photo: no reflections, no shadow from the photo's own light,
and French lines level on both sides. The light of the picture is added later, in render.py, the same for all the sets.

  python3 tools/hand/colour.py read w17     prints a first guess of the polish colours on the lit side, for LIT (then compare by eye with the photo)
  python3 tools/hand/colour.py w17          makes cache/clean/w17_*.npz, and cache/clean_w17.jpg to look at

A new set is one line in NEW, in one of three kinds:
  plain     one polish on all five nails. LIT holds its colour
  french    a base and a tip in two plain colours. LIT holds both, SMILE the line between them
  pattern   the photo itself, evened out. For drawings, leopard, marble, stones
Repairs that belong to one photo (a reflection painted over, dots redrawn) are written out in own() below, set by set.
"""
import sys
import cv2, numpy as np
from front import *
from shape import ALMOND, width

LW = np.array([.114, .587, .299], np.float32)
rgb = lambda *a: np.array(a[::-1], np.float32) / 255

# the colour of every polish on the lit side of its photo: the nail, and for a French also its tip
LIT = {'w06': (rgb(250, 188, 193), rgb(249, 250, 252)), 'w13': (rgb(241, 184, 182), rgb(198, 3, 12)), 'w02': (rgb(202, 5, 10),), 'w05': (rgb(250, 206, 212),),
       'w12': (rgb(233, 105, 153),), 'w04': (rgb(238, 185, 180),), 'w08': (rgb(236, 170, 167),), 'w11': (rgb(253, 243, 235),)}
# the French line of a set: height in the middle, and how much it drops towards the sides. The mean of the real nails, the same on both sides
SMILE = {'w06': (.705, -.090, -.135), 'w13': (.785, -.115, -.165), 'w05': (.835, -.190, -.040), 'w04': (.790, -.080, -.115)}
# new sets. nail: the one good nail that is read for all five. nails: which photo nail stands on each finger, and True to mirror it
#   'w17': {'kind': 'plain', 'nail': 'middle'}
#   'w18': {'kind': 'french', 'nail': 'index', 'tip': 'white'}                       tip: white, red, or a function of the colour
#   'w19': {'kind': 'pattern', 'nails': {'pinky': ('index', True), 'thumb': ('index', False)}}      a finger that is not listed shows its own nail
NEW = {}


def lum(c): return c @ LW
def sat(c): return c.max(-1) - c.min(-1)
def g1(s): r = int(3 * s); x = np.arange(-r, r + 1); g = np.exp(-x ** 2 / (2 * s * s)); return g / g.sum()


def sm(a, w, s):
    k = g1(s); W = np.convolve(w, k, 'same'); o = np.stack([np.convolve(a[:, i] * w, k, 'same') for i in range(a.shape[1])], 1) / np.maximum(W, 1e-5)[:, None]
    i = np.where(W > .03)[0]; return np.stack([np.interp(np.arange(len(a)), i, o[i, j]) for j in range(a.shape[1])], 1)


def rows(c, xi, ok, lo=-.10, hi=.36, s=16):
    """colour along the nail, read just right of the middle, where the photos have no reflection"""
    H = c.shape[0]; out = np.zeros((H, 3)); w = np.zeros(H)
    for y in range(H):
        k = (xi[y] > lo) & (xi[y] < hi) & ok[y]
        if k.sum() >= 6: out[y] = np.median(c[y][k], 0); w[y] = 1
    return sm(out, w, s).astype(np.float32)


def flat(c, ok, xi, zone=(-.45, .2), k=.92, s=9, lo=.62, hi=2.1, hue=1.0):
    """evens the photo's own light from side to side"""
    W = c.shape[1]; med = np.zeros((W, 3)); w = np.zeros(W)
    for x in range(W):
        q = ok[:, x]
        if q.sum() >= 24: med[x] = np.median(c[q, x], 0); w[x] = 1
    m = sm(med, w, s); z = (xi[0] > zone[0]) & (xi[0] < zone[1]); ref = m[z].mean(0); g = np.clip((ref / np.maximum(m, .02)) ** k, lo, hi)
    y = (np.maximum(lum(ref), .02) / np.maximum(lum(m), .02)) ** k; g = g ** hue * np.clip(y, lo, hi)[:, None] ** (1 - hue); return np.clip(c * g[None], 0, 1).astype(np.float32)


def heal(c, m, r=7):
    """paint over the marked places from what is around them"""
    m = (m > 0).astype(np.uint8) * 255; return cv2.inpaint(np.round(c * 255).astype(np.uint8), m, r, cv2.INPAINT_TELEA).astype(np.float32) / 255


def grow(m, r): return cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))) > 0
def poly(shape, pts): m = np.zeros(shape[:2], np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m > 0


def smile(w, f, istip, sh):
    """where the French line is in the photo, column by column"""
    c, ins, ex = front(w, f, sh); xi, v, L = grid(w); m = istip(c) & ins; H, W = m.shape; vb = np.full(W, np.nan)
    for x in range(W):
        k = np.where(ins[:, x])[0]
        if len(k) < 20: continue
        t = m[k, x].astype(float); j = int(np.argmax(np.r_[0, np.cumsum(t)] - np.r_[0, np.cumsum(1 - t)]))
        if 3 < j < len(k) - 3: vb[x] = v[k[j - 1], x]
    return xi[0], vb


curve = lambda s, x: s[0] + s[1] * x ** 2 + s[2] * x ** 4


def tipmask(w):
    xi, v, L = grid(w); d = (v - curve(SMILE[w], np.clip(xi, -1, 1))) * L; return np.clip(d / 1.6 + .5, 0, 1)[..., None]


def level(c, w, f, istip, sh):
    """slide every column so the photo's French line meets the common one"""
    x, vb = smile(w, f, istip, sh); xi, v, L = grid(w); ok = np.isfinite(vb) & (np.abs(x) < .97); vs = np.interp(x, x[ok], vb[ok])
    vs = np.convolve(np.pad(vs, 12, 'edge'), g1(4), 'same')[12:-12]; t = curve(SMILE[w], np.clip(x, -1, 1))
    vv = np.where(v > t, 1 - (1 - v) * ((1 - vs) / (1 - t)), v * vs / t); yy = (1 - vv) * L + MT - .5; xx = np.tile(np.arange(c.shape[1], dtype=np.float32), (c.shape[0], 1))
    return cv2.remap(c, xx, yy.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


red = lambda c: (c[..., 2] - c[..., 1] > .42) & (c[..., 1] < .34)
white = lambda c: sat(c) < .115
fuchsia = lambda c: (c[..., 2] - c[..., 1] > .42)
TIP = {'red': red, 'white': white}
wide = lambda col, c: np.repeat(col[:, None], c.shape[1], 1)


def calm(p, c, k=.35):
    """keep the polish's own change along the nail, and drop most of the shadow the photo added to it"""
    q = p / np.maximum(np.median(p, 0), .02); return np.clip(np.clip(q, .4, 1.6) ** k * c, 0, 1).astype(np.float32)


def unveil(c, ok, base, s=16, top=.36):
    """a soft white reflection lying over a pattern: take the white off and leave the pattern"""
    g = c[..., 1]; lo = cv2.erode(np.where(ok, g, 1).astype(np.float32), np.ones((15, 15))); lo = cv2.GaussianBlur(np.where(lo < 1, lo, base), (0, 0), s)
    a = np.clip((lo - base) / (1 - base), 0, top)[..., None]; return np.clip((c - a) / (1 - a), 0, 1)


def plain(w, f, s=40, k=.35):
    c, ins, ex = front(w, f, 5); xi, v, L = grid(w); return wide(calm(rows(c, xi, ins, s=s), LIT[w][0], k), c)


def french(w, f, istip, s=36):
    c, ins, ex = front(w, f, 5); xi, v, L = grid(w); t = istip(c); b = rows(c, xi, ins & ~grow(t, 7), s=s); q = rows(c, xi, ins & (cv2.erode(t.astype(np.uint8), np.ones((9, 9))) > 0), s=s); m = tipmask(w)
    return wide(calm(b, LIT[w][0], .3), c) * (1 - m) + wide(calm(q, LIT[w][1], .25), c) * m


def mirror(a): return a[:, ::-1]


# ---- w04, the default set: every drop is redrawn. centre, half sizes, tilt, read off the straightened photo (front.py look w04:ring ...)
DOTS={
'pinky':[(230,58,35.5,35,0),(148,121.5,28.5,39.5,8),(319,109,16,26,-24),(241,195,35.5,34,0),(327,205.6,22,35,0),(162,239,32,36.5,0),(94,272,15,33,14),(364,290,9,17,0),(242,316,37,38,0),(139,356,26,36.5,0),(328.5,328,17.5,21.5,0),(69,386,10,29,0),(232,440.5,36,39,0),(115.5,471.5,31,37.5,0),(302.5,464,22,26.5,0),(353,497,14,33,10),(369,403,9,27,0),(218.6,555.5,40,37,0),(71,528,10,30,-4),(125,592,32,38,0),(317,589.6,28,36.5,14),(226,664,44,27,0)],
'middle':[(170.8,43,22,10,-32),(240,52,21.5,20.5,0),(169.4,116,21.5,22,0),(111,131,11,27,24),(253.5,131,22.5,24,0),(115.5,203,19,33,20),(175.6,197,21.5,20.5,0),(261.7,218,28,26,0),(77,275,9,25,10),(179,283.5,26.5,23.5,0),(261,309,30.5,30,0),(101.8,313,19,28,18),(179.7,366,32.5,31.5,0),(267,406,31.5,34,0),(84.7,419.5,16,40,4),(155.8,461,24,28.5,0),(309.5,101,17,20,-14),(320,171.5,17,18,0),(320,262,20,23.5,-14),(337.5,378,20.5,29,0),(326,473.5,19,26.6,0),(362,314,10,20,0),(363,474,9,23,0),(256,516,33,37,0),(110.7,534,26,35,0),(166,569,21,23,0),(329,585.5,20.5,36,12),(239,617.6,36,36.5,0),(131.9,640,29,33,0)],
'ring':[(208,25,19,13,0),(162.6,79,24.6,26,0),(232.3,69,22,22,0),(147,149,28,30,0),(224,132,27,28,-12),(97,187,15.5,34,10),(104,122,10,23,16),(303,92,18,19.5,0),(303,157,25,25.5,0),(355,193,11,27,-6)],
'index':[(183,38,21,13,-24),(263,50,18,17,0),(179.7,107,29.4,28.4,0),(259,106,24.6,24.6,0),(115.5,170,20.5,28.5,12),(121,95,12,19,24),(328,131,17,26,-14),(80,229,10,26,12),(355,205,10,25,-10)]}
BROWN = np.array([.165, .115, .265], np.float32); DROP = np.array([.925, .945, .930], np.float32)       # read from the photo's lit side (BGR)


def drops(w, f, ground):
    S = 3; H, W = ground.shape[:2]; m = np.zeros((H * S, W * S), np.uint8)
    for x, y, a, b, t in DOTS[f]: cv2.ellipse(m, (int((x + .5) * S * 16), int((y + .5) * S * 16)), (int(a * S * 16), int(b * S * 16)), t, 0, 360, 255, -1, cv2.LINE_AA, 4)
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    lit = np.clip(cv2.GaussianBlur(m, (0, 0), 5) - cv2.GaussianBlur(np.roll(m, (7, 6), (0, 1)), (0, 0), 7), -1, 1)       # each drop is a little raised
    g = ground * (1 - .34 * np.clip(cv2.GaussianBlur(np.roll(m, (5, 4), (0, 1)), (0, 0), 4) - m, 0, 1))[..., None]
    d = np.clip(DROP * (1 + .16 * np.clip(lit, -1, .5))[..., None], 0, 1); return g * (1 - m[..., None]) + d * m[..., None]


def own(w, f):
    """the first ten sets, each with the repairs its own photo needed"""
    xi,v,L=grid(w); H,W=xi.shape; none=np.zeros((H,W),np.float32)
    if w=='w02': return plain(w,'middle',40),none
    if w=='w08': return plain(w,'ring',26,.62),none
    if w=='w06': return french(w,'index',white),none
    if w=='w13': return french(w,'index',red),none
    if w=='w04':
        if f in('pinky','middle','thumb'): return drops(w,{'thumb':'middle'}.get(f,f),np.ones((H,W,3),np.float32)*BROWN),none
        c,ins,ex=front(w,'ring',5); base=wide(calm(rows(c,xi,ins&(v<.70),s=36),LIT[w][0],.3),c); m=tipmask(w); tip=drops(w,f,np.ones((H,W,3),np.float32)*BROWN); return base*(1-m)+tip*m,none
    if w=='w05' and f in('pinky','index','thumb'):
        c,ins,ex=front(w,'index',6); q=level(c,w,'index',fuchsia,6); base=wide(calm(rows(c,xi,ins&(v<.74),s=36),LIT[w][0],.3),c); m=tipmask(w)
        t=curve(SMILE[w],np.clip(xi,-1,1)); d=np.clip((v-t)/(1-t),0,1); n=40; k0=ins&(np.abs(xi)<.42)&(v>t+.004); p=np.array([np.median(q[k0&(d>=i/n)&(d<(i+1.5)/n)],0) if (k0&(d>=i/n)&(d<(i+1.5)/n)).sum()>5 else [np.nan]*3 for i in range(n)]); g=np.isfinite(p[:,0]); p=np.stack([np.interp(np.arange(n),np.where(g)[0],p[g,i]) for i in range(3)],1)
        p=np.stack([np.convolve(np.pad(p[:,i],4,'edge'),g1(1.3),'same')[4:-4] for i in range(3)],1)*1.22; tip=np.stack([np.interp(d,(np.arange(n)+.7)/n,p[:,i]) for i in range(3)],-1).astype(np.float32); return np.clip(base*(1-m)+tip*m,0,1),none
    if w=='w05':
        c,ins,ex=front(w,f,7); c=heal(c,grow((c.min(-1)>.50)|((lum(c)>.55)&(v<.22)),7)&ins,9); return np.clip(flat(c,ins,xi,(-.4,.1),.55,s=34)*1.10,0,1),none
    if w=='w12' and f!='ring': return plain(w,'index',40,.45),none
    if w=='w12':
        c,ins,ex=front(w,f,8); c=heal(c,grow((c.min(-1)>.72),4)&ins,7); c=unveil(c,ins,.40); a=flat(c,ins,xi,(-.2,.25),.6,s=22); return np.clip(a*1.06,0,1),none
    if w=='w11':
        g={'pinky':'middle','thumb':'index'}.get(f,f); c,ins,ex=front(w,g,6); a=flat(c,ins&(v<.98),xi,(-.3,.2),.60,s=22,hi=1.5); a=np.clip(a*({'index':1.10,'ring':1.03}.get(g,1.0))*np.array([1.0,1.0,1.01],np.float32),0,1)
        if g=='index': a=heal(a,grow(poly(a.shape,[(150,560),(215,560),(215,800),(150,800)])&(lum(a)>.965),2),5)
        if g=='middle': m=np.clip((v-.34)/.20,0,1)[...,None]; m=m*m*(3-2*m); a=LIT[w][0]*(1-m)+a*m
        k=np.clip(ex*1.0,0,1)[...,None]; a=np.clip(a*(1-k)+c*np.where(xi>.55,1.13 if g=='middle' else 1.02,1.0)[...,None]*k,0,1); return (mirror(a),mirror(ex)) if f=='pinky' else (a,ex)
    if w=='w03':
        g={'pinky':'index','thumb':'index'}.get(f,f); c,ins,ex=front(w,g,{'index':13,'ring':10}.get(g,6))
        if g=='ring':
            c=heal(c,poly(c.shape,[(122,560),(138,520),(154,528),(162,600),(162,640),(150,652),(128,640)])|poly(c.shape,[(186,622),(202,622),(202,656),(186,656)]),9); return flat(c,ins&(v>.22),xi,(-.5,.0),.95),none
        a=flat(c,ins,xi,(-.15,.35),.85,hue=.35); return (mirror(a) if f=='pinky' else a),none
    if w=='w07':
        g={'pinky':'middle','ring':'index','thumb':'index'}.get(f,f); c,ins,ex=front(w,g,7); Y=lum(c)
        if g=='index': c=heal(c,poly(c.shape,[(112,300),(150,300),(190,470),(186,650),(150,660),(128,560)])&(xi<-.18)&(v<.62),13)
        if g=='middle': c=heal(c,poly(c.shape,[(120,400),(150,400),(160,560),(180,660),(110,660),(108,520)]),13)
        lightq=ins&(Y>.55); a=flat(c,lightq,xi,(-.2,.25),.9); m=lum(a); t=np.clip((m-.10)/.62,0,1)[...,None]; wht_=np.array([.80,.835,.865],np.float32); blk=np.array([.075,.07,.085],np.float32); b=blk*(1-t)+wht_*t; a=.35*a+.65*b
        return (mirror(a) if f in('pinky','ring') else a),none


def make(w, f):
    """colour (front view), and what sticks out past the nail"""
    n = NEW.get(w)
    if not n: return own(w, f)
    if n['kind'] == 'plain': a = plain(w, n['nail'])
    elif n['kind'] == 'french': a = french(w, n['nail'], TIP.get(n['tip'], n['tip']))
    else:
        g, flip = n.get('nails', {}).get(f, (f, False)); c, ins, ex = front(w, g, n.get('shrink', 6)); xi, v, L = grid(w)
        c = heal(c, grow((c.min(-1) > n.get('glare', 9)), 5) & ins, 7)          # glare: how white a reflection is; left out, nothing is painted over
        a = flat(c, ins, xi, k=n.get('even', .6), s=22); return (mirror(a), mirror(ex)) if flip else (a, ex)
    return a, np.zeros(a.shape[:2], np.float32)


def seal(w, a, ex):
    """nothing of the skin at the cuticle: the last rows repeat the ones before them"""
    a = np.array(a); L = grid(w)[2]; y0 = int(MT + (1 - .05) * L); n = len(a) - y0
    if (w in ('w07', 'w12', 'w11', 'w05', 'w03') or NEW.get(w, {}).get('kind') == 'pattern') and ex[y0:].max() == 0: a[y0:] = a[y0 - n:y0][::-1]
    return a


if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == 'read':
        for w in args[1:]:
            for f in FOUR:
                if not (CACHE / f'up/{w}_{f}.npz').exists(): continue
                c, ins, ex = front(w, f, 5); xi, v, L = grid(w); z = ins & (np.abs(xi) < .9)
                say = lambda k: 'rgb(%d, %d, %d)' % tuple(np.round(np.percentile(c[k], 67, axis=0)[::-1] * 255)); print(w, f, 'nail', say(z & (v > .25) & (v < .60)), ' tip', say(z & (v > .88)))
        sys.exit()
    (CACHE / 'clean').mkdir(parents=True, exist_ok=True)
    for w in args or SETS:
        xi, v, L = grid(w); ins = (np.abs(xi) <= width(np.clip(v, 0, 1), SHAPE.get(w, ALMOND))).astype(np.float32); cs = []
        for f in ORDER:
            a, ex = make(w, f); a = seal(w, a, ex); np.savez_compressed(CACHE / f'clean/{w}_{f}.npz', a=np.round(a * 65535).astype(np.uint16), ex=np.round(ex * 255).astype(np.uint8))
            m = np.maximum(ins, ex)[..., None]; cs.append(np.round((a * m + (1 - m) * .93) * 255).astype(np.uint8))
        cv2.imwrite(str(CACHE / f'clean_{w}.jpg'), row(cs), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(CACHE / f'clean_{w}.jpg', flush=True)
