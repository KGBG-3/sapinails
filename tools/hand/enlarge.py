"""Step 2: every nail, cut out of its photo and enlarged four times with Real-ESRGAN, so edges and patterns stay crisp on a phone.

It runs on a plain CPU (a few seconds a nail) and sends nothing anywhere. The model comes from the PyPI package
realesrgan-ncnn-py; the first run downloads it into cache/model. Needs:  pip install ncnn opencv-python-headless scipy

  python3 tools/hand/enlarge.py w17          all four nails of a set
  python3 tools/hand/enlarge.py w17:index    one nail
"""
import subprocess, sys, tempfile, time, zipfile
import cv2, ncnn, numpy as np
from photos import CACHE, AXIS, FOUR, EDGE, LINE, src

MODEL = CACHE / 'model'


def get_model():
    if (MODEL / 'realesrgan-x4plus.bin').exists(): return
    MODEL.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([sys.executable, '-m', 'pip', 'download', 'realesrgan-ncnn-py', '--no-deps', '--only-binary=:all:', '--platform', 'manylinux1_x86_64',
                        '--python-version', '3.12', '--implementation', 'cp', '-d', d], check=True)
        import pathlib
        z = zipfile.ZipFile(next(pathlib.Path(d).glob('*.whl')))
        for n in z.namelist():
            if n.endswith(('realesrgan-x4plus.param', 'realesrgan-x4plus.bin')): (MODEL / n.split('/')[-1]).write_bytes(z.read(n))


def net():
    get_model(); n = ncnn.Net(); o = n.opt
    # the half-precision shortcuts give a broken picture on some CPUs, so they are all off
    o.use_vulkan_compute = o.use_fp16_packed = o.use_fp16_storage = o.use_fp16_arithmetic = o.use_bf16_storage = False
    n.load_param(str(MODEL / 'realesrgan-x4plus.param')); n.load_model(str(MODEL / 'realesrgan-x4plus.bin')); return n


def enlarge(n, im):
    x = np.ascontiguousarray((cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype(np.float32) / 255).transpose(2, 0, 1))        # ncnn only borrows this memory: it needs a name here, and a clone() below
    with n.create_extractor() as ex:
        ex.input('data', ncnn.Mat(x).clone()); _, o = ex.extract('output')
    return cv2.cvtColor(np.round(np.clip(np.array(o).transpose(1, 2, 0), 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)


if __name__ == '__main__':
    (CACHE / 'up').mkdir(parents=True, exist_ok=True); n = None
    for a in sys.argv[1:] or list(AXIS):
        w, _, one = a.partition(':')
        for f in [one] if one else FOUR:
            out = CACHE / f'up/{w}_{f}.npz'
            if out.exists() or f not in AXIS[w]: continue
            n = n or net(); im, A, p, e = src(w, f); Ai = cv2.invertAffineTransform(A.astype(np.float64)); q = p @ Ai[:, :2].T + Ai[:, 2]
            m = 16; x0, y0 = np.floor(q.min(0)).astype(int) - m; x1, y1 = np.ceil(q.max(0)).astype(int) + m; H, W = im.shape[:2]
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1); t = time.time(); u = enlarge(n, im[y0:y1, x0:x1])
            back = np.hstack([A[:, :2] / 4, (A[:, :2] @ (np.array([x0, y0]) + .5 / 4 - .5) + A[:, 2])[:, None]])       # enlarged -> crop
            np.savez_compressed(out, im=u, M=back); print(w, f, u.shape, round(time.time() - t, 1), 's', flush=True)
