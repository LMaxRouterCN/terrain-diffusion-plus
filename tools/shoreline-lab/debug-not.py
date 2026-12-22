# -*- coding: utf-8 -*-
# debug-not.py: v2 控制组自检 -- F0(全浮点)notch~92px 在连续场里不可能,
# 定位列, dump 现场(湿行区间/连续性/孤立湿格/yc). 装置不干净则 v2 数字全废.
import numpy as np

COLS, ROWS, R, STEP = 520, 160, 8.0, 0.2
DEPTH, P_EXP, SURF0 = 5.0, 0.7, 100.37

def smoothstep(x):
    x = 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)
    return x * x * (3.0 - 2.0 * x)

def d8_centerline():
    segs = [(120, 0), (17, 1), (140, 0), (28, 0.5), (195, 0)]
    ys, y = [], 60.0
    for n, slope in segs:
        for _ in range(n):
            y += slope; ys.append(y)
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

def stamp_uniform(samples):
    prof = np.zeros((ROWS, COLS), dtype=np.float32)
    for (c, r) in samples:
        lim = max(0.55, R + 0.35)
        c0 = max(0, int(c - lim - 1)); c1 = min(COLS - 1, int(c + lim + 1))
        r0 = max(0, int(r - lim - 1)); r1 = min(ROWS - 1, int(r + lim + 1))
        if r1 < r0 or c1 < c0: continue
        rr = np.arange(r0, r1 + 1)[:, None] + 0.5
        cc2 = np.arange(c0, c1 + 1)[None, :] + 0.5
        x = np.clip(1.0 - np.hypot(rr - r, cc2 - c) / lim, 0.0, 1.0)
        np.maximum(prof[r0:r1+1, c0:c1+1], x*x*(3-2*x), out=prof[r0:r1+1, c0:c1+1])
    return prof

dense = hermite_samples(d8_centerline(), STEP)
prof = stamp_uniform(dense)
profCarve = np.power(prof, P_EXP)
yc = np.zeros(COLS)
for (c, r) in dense: yc[int(c)] = r
ccA = np.arange(COLS, dtype=float)
riA = np.arange(ROWS, dtype=float)[:, None]

for wall, slope in [(0.04, 0.025), (0.10, 0.025)]:
    surf = SURF0 - slope * ccA
    T = surf[None, :] + wall * np.abs(riA - yc[None, :])
    bed = T - DEPTH * profCarve
    wet = bed <= surf[None, :]
    top = np.full(COLS, np.nan); bot = np.full(COLS, np.nan)
    for c in range(COLS):
        col = np.nonzero(wet[:, c])[0]
        if col.size: top[c], bot[c] = col[0], col[-1]
    d1t = np.abs(np.diff(top)); d1b = np.abs(np.diff(bot))
    pt = int(np.nanargmax(d1t)); pb = int(np.nanargmax(d1b))
    print(f'=== wall={wall} slope={slope} ===')
    print(f'top-notch {d1t[pt]:.0f}px @c={pt}   bot-notch {d1b[pb]:.0f}px @c={pb}')
    print(f'top range [{np.nanmin(top):.0f},{np.nanmax(top):.0f}]  bot range [{np.nanmin(bot):.0f},{np.nanmax(bot):.0f}]')
    bt = np.where(d1t > 10)[0]; bb = np.where(d1b > 10)[0]
    print(f'top jumps>10 at cols {bt.tolist()[:12]}')
    print(f'bot jumps>10 at cols {bb.tolist()[:12]}')
    for c in sorted(set([pt-1, pt, pt+1, pb-1, pb, pb+1])):
        if 0 <= c < COLS:
            col = np.nonzero(wet[:, c])[0]
            gaps = np.where(np.diff(col) > 1)[0]
            extra = f'  断点={[(col[g], col[g+1]) for g in gaps]}' if gaps.size else ''
            print(f'  c={c}: top={top[c]:.0f} bot={bot[c]:.0f} yc={yc[c]:.0f} wet[{col[0]}..{col[-1]}] n={col.size}{extra}')
    # 全场湿列连续性扫描
    noncontig = 0
    for c in range(COLS):
        col = np.nonzero(wet[:, c])[0]
        if col.size and np.any(np.diff(col) > 1): noncontig += 1
    print(f'湿列非连续的列数: {noncontig}')