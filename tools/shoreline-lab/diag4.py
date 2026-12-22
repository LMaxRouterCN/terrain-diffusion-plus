# -*- coding: utf-8 -*-
# diag4: trial4 全零诊断 —— 直接量 D 变体(稀疏圆盘=游戏现状)的场与等值线
# 假设1: 0.5 等值线没交到河 (场峰值 < 0.5, 软边公式在稀疏采样下塌了)
# 假设2: 等值线交到了但岸线过平, 二阶差分峰值达不到 3
# 假设3: 等值线交到了且岸线有折, 但 cusp_report 的索引切片错了
import os
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
COLS, ROWS, R = 520, 160, 8.0

def d8_centerline():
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

def stamp_discs(samples, radius_at):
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

rows = d8_centerline()
sparse = hermite_samples(rows, 1.0)
prof = stamp_discs(sparse, lambda c, r: R)
print('field: min=%.3f max=%.3f mean=%.3f' % (prof.min(), prof.max(), prof.mean()))
print('field >=0.5 cells:', int((prof >= 0.5).sum()))
top, bot = contours(prof)
print('top: finite=%d nan=%d' % (int(np.isfinite(top).sum()), int(np.isnan(top).sum())))
print('bot: finite=%d nan=%d' % (int(np.isfinite(bot).sum()), int(np.isnan(bot).sum())))
if np.isfinite(top).any():
    v = top[np.isfinite(top)]
    print('top values head:', v[:12].astype(int).tolist())
    print('top values mid :', v[240:252].astype(int).tolist())
    idx = np.nonzero(np.isfinite(top))[0]
    w = top[idx[0]:idx[-1]+1]
    d2 = np.abs(np.diff(np.diff(w)))
    print('top |d2| max=%.2f  p99=%.2f  count>=3: %d  count>=2: %d' %
          (d2.max(), float(np.quantile(d2, 0.99)), int((d2 >= 3).sum()), int((d2 >= 2).sum())))
    # 与 v3 对照: v3 D 变体同判据应有大量尖点; 若这里 count>=3=0, 判据在 v4 失效
    print('top unique values:', np.unique(w).astype(int).tolist())