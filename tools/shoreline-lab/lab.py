# -*- coding: utf-8 -*-
# shoreline-lab v3: 修正场尺寸乌龙(v2场64列宽, 河500列长, 只露出纯直线段=全零无意义)
# 场 520x160, D8 河全程入画, 拐角标记, 拐角/远处尖点分开计。
# 变体: A 密集0.2px等宽 / D 稀疏1.0px等宽(模拟每沟道格一盖章, 真实密度未知两覆盖)
#       B 密集+曲率耦合 / E 稀疏+半径整数量化 / F 稀疏+钳位骤减(c=250, R 8->3)
import math, struct, zlib, os
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
os.makedirs(OUT, exist_ok=True)
COLS, ROWS, R, CORNERS = 520, 160, 8.0, [120, 137, 277, 305]

def smoothstep(x):
    x = 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)
    return x * x * (3.0 - 2.0 * x)

def d8_centerline():
    # 记忆122④实测结构: 水平38->45度->水平->2:1->水平; y 基线 60 居中
    segs = [(120, 0), (17, 1), (140, 0), (28, 0.5), (195, 0)]
    ys, y = [], 60.0
    for n, slope in segs:
        for _ in range(n):
            y += slope
            ys.append(y)
    return np.round(np.array(ys))

def hermite_samples(rows, step):
    n = len(rows); pts = []
    for i in range(n - 1):
        p0, p1 = float(rows[i]), float(rows[i + 1])
        m0 = (float(rows[min(i + 1, n - 1)]) - float(rows[max(i - 1, 0)])) * 0.5
        m1 = (float(rows[min(i + 2, n - 1)]) - float(rows[i])) * 0.5
        t = 0.0
        while t < 1.0:
            h00 = 2*t**3 - 3*t**2 + 1; h10 = t**3 - 2*t**2 + t
            h01 = -2*t**3 + 3*t**2;    h11 = t**3 - t**2
            pts.append((i + t, p0*h00 + m0*h10 + p1*h01 + m1*h11))
            t += step
    pts.append((n - 1.0, float(rows[-1])))
    return np.array(pts)

def curvature_hat(samples, step):
    # 曲率信号: 转角/弧长, 全部降到 n-2 对齐 (相邻两段), 2px 窗口按 step 参数化。
    d = np.diff(samples, axis=0)              # n-1 步向量
    ds = np.linalg.norm(d, axis=1)            # n-1 段长
    th = np.arctan2(d[:, 1], d[:, 0])         # n-1 航向
    dth = np.abs(np.diff(th)); dth = np.minimum(dth, math.pi)  # n-2
    ds_mid = 0.5 * (ds[:-1] + ds[1:])        # n-2 相邻两段中点弧长
    kap = np.where(ds_mid > 1e-9, dth / np.maximum(ds_mid, 1e-9), 0.0)
    k = max(1, int(round(2.0 / step)))       # ~2px 平滑窗
    if k > 1:
        kap = np.convolve(kap, np.ones(k) / k, mode='same')
    ref = np.quantile(kap, 0.99) + 1e-9
    return np.clip(kap / ref, 0.0, 1.0)

def stamp(samples, radius_at):
    prof = np.zeros((ROWS, COLS), dtype=np.float32)
    for (c, r) in samples:
        Rl = radius_at(c, r)
        lim = max(0.55, Rl + 0.35)
        c0 = max(0, int(c - lim - 1)); c1 = min(COLS - 1, int(c + lim + 1))
        r0 = max(0, int(r - lim - 1)); r1 = min(ROWS - 1, int(r + lim + 1))
        if r1 < r0 or c1 < c0: continue
        rr = np.arange(r0, r1 + 1)[:, None] + 0.5
        cc = np.arange(c0, c1 + 1)[None, :] + 0.5
        x = np.clip(1.0 - np.hypot(rr - r, cc - c) / lim, 0.0, 1.0)
        np.maximum(prof[r0:r1+1, c0:c1+1], x*x*(3-2*x), out=prof[r0:r1+1, c0:c1+1])
    return prof

def contours(prof):
    m = prof >= 0.5
    top = np.full(COLS, np.nan); bot = np.full(COLS, np.nan)
    for c in range(COLS):
        col = np.nonzero(m[:, c])[0]
        if col.size: top[c], bot[c] = col[0], col[-1]
    return top, bot

def cusp_report(bank):
    # |二阶差分| 折率: 真尖点>=3 / 轻微>=2; 输出 (近拐角数, 远处数, 峰值, 位置表)
    idx = np.nonzero(np.isfinite(bank))[0]
    if idx.size < 3: return 0, 0, 0.0, []
    v = bank[idx[0]:idx[-1] + 1]
    d = np.abs(np.diff(np.diff(v)))
    pos = (idx[0] + np.nonzero(d >= 3)[0] + 1).tolist()
    near = sum(1 for p in pos if any(abs(p - cc) <= 6 for cc in CORNERS))
    far = len(pos) - near
    return near, far, float(d.max()), pos[:8]

def write_png(path, rgb):
    h, w, _ = rgb.shape
    raw = b''.join(b'\x00' + rgb[i].tobytes() for i in range(h))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))

rows = d8_centerline()
dense = hermite_samples(rows, 0.2)
sparse = hermite_samples(rows, 1.0)
kapD = curvature_hat(dense, 0.2)
kapS = curvature_hat(sparse, 1.0)
def kap_of(kap, samples):
    def f(c, r):
        i = min(max(int(round((c - samples[0, 0]) / (samples[1, 0] - samples[0, 0]))), 0), len(kap) - 1)
        return kap[i]
    return f

variants = [
    ('A-dense-uniform', stamp(dense, lambda c, r: R), (120,120,120)),
    ('D-sparse-uniform', stamp(sparse, lambda c, r: R), (30,30,150)),
    ('B-dense-curve', stamp(dense, lambda c, r: R * (1.0 + 0.20 * kap_of(kapD, dense)(c, r))), (40,170,70)),
    ('E-sparse-quant', stamp(sparse, lambda c, r: max(1.0, float(np.floor(R * (1.0 + 0.35 * kap_of(kapS, sparse)(c, r)))))), (128,60,160)),
    ('F-sparse-confjump', stamp(sparse, lambda c, r: (R if c < 250 else 3.0)), (230,140,40)),
]
GAP = 6
canvas = np.full((ROWS + 16, (COLS + GAP) * len(variants), 3), 255, dtype=np.uint8)
print(f'{"variant":20s} near(±6) far max  positions...')
for i, (name, prof, tag) in enumerate(variants):
    top, bot = contours(prof)
    nt, ft, mt, pt = cusp_report(top)
    nb, fb, mb, pb = cusp_report(bot)
    print(f'{name:20s} {nt+nb:8d} {ft+fb:4d} {max(mt, mb):5.1f}  top@{pt} bot@{pb}')
    m = prof >= 0.5
    img = np.full((ROWS, COLS, 3), 255, dtype=np.uint8)
    img[m] = (185, 215, 235)
    img[m ^ np.roll(m, 1, axis=0) | (m ^ np.roll(m, 1, axis=1))] = (30, 60, 120)
    ox = i * (COLS + GAP)
    canvas[16:16+ROWS, ox:ox+COLS] = img
    canvas[0:10, ox:ox+COLS] = tag
    for cc in CORNERS:          # 拐角红线标记
        canvas[10:16, ox+cc] = (200, 30, 30)
out = os.path.join(OUT, 'fan-seam-trial3.png')
write_png(out, canvas)
print('PNG=' + out)