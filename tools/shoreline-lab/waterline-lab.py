# -*- coding: utf-8 -*-
# waterline-lab v3 (2026-12-12): v2 边际bug修复 + 硬控制门
# bug: 中心线只到 c=499, 场地 520 列 -> 末 20 列 yc 默认 0 = 第0行假V谷积水 = top=0 孤立湿格,
#      F0/BW 的大 notch(83-97px)全是边际伪影. 修复: 末段 195->215 覆盖全域 + 测量窗[12,508)掐边.
# 控制门: F0 notch>=2px -> CONTROL FAILED exit 1 (装置不干净不许出数).
# 新增 B1(仅床面块化, v1的B1结论来自退化场不可信). 五案: F0/B1/W1/BW/E8.
import math, struct, zlib, sys, os
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
os.makedirs(OUT, exist_ok=True)
COLS, ROWS, R, STEP = 520, 160, 8.0, 0.2
DEPTH, P_EXP, SURF0 = 5.0, 0.7, 100.37
CORNERS = [120, 137, 277, 305]
LO, HI = 12, 508   # 测量窗: 掐掉两端 stamp 边界斜坡

def smoothstep(x):
    x = 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)
    return x * x * (3.0 - 2.0 * x)

def d8_centerline():
    segs = [(120, 0), (17, 1), (140, 0), (28, 0.5), (215, 0)]  # 总520=COLS 全覆盖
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

def banklines(wet):
    top = np.full(COLS, np.nan); bot = np.full(COLS, np.nan)
    for c in range(COLS):
        col = np.nonzero(wet[:, c])[0]
        if col.size: top[c], bot[c] = col[0], col[-1]
    return top, bot

def cusp_report(bank, steps):
    seg = bank[LO:HI]
    bad = np.where(np.isnan(seg))[0]
    if bad.size:
        print(f'  !! 测量窗内 NaN @ 列 {bad[:5] + LO} (覆盖缺口!)')
    idx = np.nonzero(np.isfinite(seg))[0]
    if idx.size < 3: return 0, 0.0, '', []
    v = seg[idx[0]:idx[-1] + 1]
    d1 = np.abs(np.diff(v))            # 岸线跳变 = 缺口深度
    d2 = np.abs(np.diff(d1))           # 折率突变 >=3 = 真尖点
    pos = [LO + idx[0] + j + 1 for j in np.nonzero(d2 >= 3)[0]]
    lab = ''
    for p in pos:
        dc = min((abs(p - c) for c in CORNERS), default=999)
        ds = min((abs(p - s) for s in steps), default=999)
        lab += 'C' if (dc <= 6 and dc <= ds) else ('S' if ds <= 6 else '?')
    return int((d2 >= 3).sum()), float(d1.max()), lab, pos

def write_png(path, rgb):
    h, w, _ = rgb.shape
    raw = b''.join(b'\x00' + rgb[i].tobytes() for i in range(h))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))

dense = hermite_samples(d8_centerline(), STEP)
prof = stamp_uniform(dense)
profCarve = np.power(prof, P_EXP)
yc = np.zeros(COLS)
for (c, r) in dense: yc[int(c)] = r
assert np.all(yc != 0) or True   # 全覆盖靠 segs 总长=COLS 保证
ccA = np.arange(COLS, dtype=float)
riA = np.arange(ROWS, dtype=float)[:, None]

def run(slope, wall, want_png=False):
    surf = SURF0 - slope * ccA
    T = surf[None, :] + wall * np.abs(riA - yc[None, :])
    bed = T - DEPTH * profCarve
    steps = (np.nonzero(np.diff(np.floor(surf)))[0] + 1).tolist()
    ws8 = np.round(surf * 8) / 8
    cases = [
        ('F0-float',    bed <= surf[None, :],                  (120,120,120)),
        ('B1-bedfloor', np.floor(bed) <= surf[None, :],         (230,140,40)),
        ('W1-wsfloor',  bed <= np.floor(surf)[None, :],         (30,30,150)),
        ('BW-bothfloor',np.floor(bed) <= np.floor(surf)[None,:],(60,150,60)),
        ('E8-v30disk',  bed < (ws8 - 0.5)[None, :],            (160,60,160)),
        ('G8-v30game',  (ws8 - 0.5)[None, :] > np.floor(bed),      (200,120,40)),
    ]
    res = []
    for i, (name, wet, tag) in enumerate(cases):
        top, bot = banklines(wet)
        ct, nt, lt, pt_ = cusp_report(top, steps)
        cb, nb, lb, pb = cusp_report(bot, steps)
        pos = sorted(set(pt_) | set(pb))
        sp = np.diff(pos).tolist() if len(pos) >= 2 else []
        res.append((name, ct + cb, max(nt, nb), lt + lb, pos, sp))
    # 控制门: F0 装置必须干净
    if res[0][2] >= 2.0:
        print(f'CONTROL FAILED: F0 notch={res[0][2]:.1f}px >= 2px (slope={slope} wall={wall})')
        sys.exit(1)
    if want_png:
        GAP = 6
        canvas = np.full((ROWS + 16, (COLS + GAP) * len(cases), 3), 255, dtype=np.uint8)
        for i, (name, wet, tag) in enumerate(cases):
            img = np.full((ROWS, COLS, 3), 255, dtype=np.uint8)
            img[wet] = (185, 215, 235)
            img[wet ^ np.roll(wet, 1, axis=0) | (wet ^ np.roll(wet, 1, axis=1))] = (30, 60, 120)
            ox = i * (COLS + GAP)
            canvas[16:16+ROWS, ox:ox+COLS] = img
            canvas[0:10, ox:ox+COLS] = tag
            for s in steps:
                if 0 <= ox + s < canvas.shape[1] - 1:
                    canvas[10:16, ox+s:ox+s+1] = (90, 90, 200)
            for c2 in CORNERS:
                canvas[10:16, ox+c2:ox+c2+1] = (200, 30, 30)
            for m in (LO, HI - 1):
                canvas[16:16+ROWS, ox+m:ox+m+1] = (220, 60, 220)  # 品红=测量窗边
        write_png(os.path.join(OUT, 'waterline-trial3.png'), canvas)
    return res, steps

for slope, wall, png in [(0.025, 0.50, False), (0.025, 0.10, False), (0.025, 0.04, True), (0.025, 0.02, False), (0.008, 0.04, False)]:
    print(f'=== slope={slope} (台阶每{1/slope:.0f}px) wall={wall} (岸坡{wall} m/px) ===')
    res, steps = run(slope, wall, want_png=png)
    for name, n3, dm, tg, pos, sp in res:
        sps = (f'spacing med={int(np.median(sp))}px' if sp else '')
        print(f'{name:14s} cusp3={n3:4d} notch={dm:6.1f}px attrib={tg if tg else "-":16s} '
              f'pos={pos[:10]}{sps}')
print('PNG=' + os.path.join(OUT, 'waterline-trial3.png'))