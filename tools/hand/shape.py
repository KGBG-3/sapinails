"""The nail as a solid: a tube (the C-curve) turned with the finger and cut to a shape. It is symmetric by construction."""
import numpy as np

TM = np.deg2rad(55)                                      # half of the C-curve
#         cuticle length, its roundness, where the taper starts, how round the sides are, how blunt the tip is
ALMOND = (.19, 2.3, .42, 1.55, .58)
OVAL = (.22, 2.3, .50, 2.4, .50)
SOFT = (.21, 2.3, .44, 1.65, .53)


def width(v, shape):
    """half width (0..1) along the nail: v=0 the lowest point of the cuticle, v=1 the tip"""
    v = np.clip(np.asarray(v, float), 0, 1); b, n, vm, p, q = shape
    lo = (1 - np.clip(1 - v / b, 0, 1) ** n) ** (1 / n); hi = (1 - np.clip((v - vm) / (1 - vm), 0, 1) ** p) ** q
    return lo * hi


class Nail:
    """cx, cy: lowest point of the cuticle on the ridge; lean: degrees to the right; hw: real half width; phi: turn of the finger; ratio: length to full width"""
    def __init__(s, cx, cy, lean, hw, phi, ratio, shape, drop=.07):
        s.c = np.array([cx, cy], float); a = np.deg2rad(lean); s.X = np.array([np.cos(a), np.sin(a)]); s.Y = np.array([np.sin(a), -np.cos(a)])
        s.R = hw / np.sin(TM); s.hw = hw; s.p = np.deg2rad(phi); s.L = 2 * hw * ratio; s.shape = shape; s.drop = drop * s.L

    def shift(s, v): return -s.drop * np.clip(v, 0, 1) ** 2 * np.sin(s.p)          # the tip bends down: seen from the side it moves

    def edge(s, v):
        th = np.arcsin(np.clip(width(v, s.shape) * np.sin(TM), 0, 1)); lo = np.maximum(-th, -np.pi / 2 - s.p); hi = np.minimum(th, np.pi / 2 - s.p)
        f = lambda t: s.R * (np.sin(t + s.p) - np.sin(s.p)) + s.shift(v)
        return f(lo), f(hi)

    def outline(s, n=400):
        t = (1 - np.cos(np.linspace(0, np.pi, n))) / 2; l, r = s.edge(t); y = t * s.L
        q = np.vstack([np.stack([l, y], 1), np.stack([r, y], 1)[::-1]]); return s.c + q[:, :1] * s.X + q[:, 1:] * s.Y
