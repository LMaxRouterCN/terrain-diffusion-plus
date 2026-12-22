# -*- coding: utf-8 -*-
# shoreline-lab v4: 胶囊章试验 (fan-seam trial4, 2026-12-13)
# 机制 (记忆122④): 瓣 = 等宽河带沿 D8 折线中心线摊开时, 相邻圆盘章(每沟道格一章)
# 的边界弧相交切割出扇形瓣。圆盘圆心不同 => 弧相交 => 尖点(瓣)。
# 胶囊章: 每相邻格中心对盖一个"点到线段距离场"章 (= 线段 Minkowski 和 圆盘)。
# 相邻胶囊共享端点 => 端点半圆同圆心同半径 => 并集边界只剩直线平行段 + 单一连续弧,
# 相交弧数学上消失 => 瓣消失。章数与现状同量级 (n-1 段 vs n 盘)。
# 锥形胶囊 (两端半径插值) 天然支持沿程变宽且不破坏端点圆共享 => 光滑性保持。
# 变体: A 密集0.2px圆盘(参照) / D 稀疏1.0px圆盘(=游戏现状每格一章)
#       G 胶囊等宽 / G2 胶囊+曲率耦合宽度(对标 v3-B, 验证变宽不破光滑)
# 判据: 与 v3 lab.py 完全相同的 |二阶差分|>=3 尖点统计; near=拐角±6内, far=其余。
# 注意: 胶囊在凹拐角处两平行线相交出合法尖角(折线 offset 的正确形状), 计入 near,
#       与瓣(多余弧交割, 计入 far)机制不同, 判读分开看。
import math, struct, zlib, os
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
os.makedirs(OUT, exist_ok=True)
COLS, ROWS, R, CORNERS = 520, 160, 8.0, [120, 137, 277, 305]

def smoothstep(x):
    x = 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)
    return x * x * (3.0 - 2.0 * x)

def d8_centerline():
    # 与 v3 相同: 记忆122④实测结构 (水平->45度x17->水平->2:1斜率x14->水平), y 基线 60
    segs = [(120, 0), (17, 1), (140, 0), (28, 0.5), (195, 0)]
    ys, y = [], 60.0
    for n, slope in segs:
        for _ in range(n):
            y += slope
            ys.append(y)
    return np.round(np.array(ys))

def hermite_samples(rows, step):
    # 与 v3 相同: Catmull-Rom 型 Hermite 插值, step=采样步长(px)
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
    # 与 v3 相同: 转角/弧长曲率信号, 2px 窗平滑, 99 分位归一
    d = np.diff(samples, axis=0)
    ds = np.linalg.norm(d, axis=1)
    th = np.arctan2(d[:, 1], d[:, 0])
    dth = np.abs(np.diff(th)); dth = np.minimum(dth, math.pi)
    ds_mid = 0.5 * (ds[:-1] + ds[1:])
    kap = np.where(ds_mid > 1e-9, dth / np.maximum(ds_mid, 1e-9), 0.0)
    k = max(1, int(round(2.0 / step)))
    if k > 1:
        kap = np.convolve(kap, np.ones(k) / k, mode='same')
    ref = np.quantile(kap, 0.99) + 1e-9
    return np.clip(kap / ref, 0.0, 1.0)

def kap_of(kap, samples):
    # 与 v3 相同: 按参数化把曲率信号取成 radius_at(c, r)
    def f(c, r):
        i = min(max(int(round((c - samples[0, 0]) / (samples[1, 0] - samples[0, 0]))), 0), len(kap) - 1)
        return kap[i]
    return f

def stamp_discs(samples, radius_at):
    # v3 stamp 复刻 (逐采样点软边圆盘): 瓣的对照基线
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

def stamp_capsules(samples, radius_at):
    # [trial4 新增] 胶囊章: 相邻采样点对=一段, 点到线段距离场, 软边公式与圆盘版同构
    # (lim = R + 0.35, x = clip(1 - d/lim), 0.5 等值线位置一致 => A/D/G 公平对照)
    # 端点 clamp 的向量投影; 锥形半径 Rline = Ra + t*(Rb-Ra), 等宽时退化为圆柱胶囊
    prof = np.zeros((ROWS, COLS), dtype=np.float32)
    for i in range(len(samples) - 1):
        ax, ay = float(samples[i, 0]), float(samples[i, 1])
        bx, by = float(samples[i + 1, 0]), float(samples[i + 1, 1])
        Ra = radius_at(ax, ay); Rb = radius_at(bx, by)
        lim = max(0.55, max(Ra, Rb) + 0.35)
        c0 = max(0, int(min(ax, bx) - lim - 1)); c1 = min(COLS - 1, int(max(ax, bx) + lim + 1))
        r0 = max(0, int(min(ay, by) - lim - 1)); r1 = min(ROWS - 1, int(max(ay, by) + lim + 1))
        if c1 < c0 or r1 < r0: continue
        cc = np.arange(c0, c1 + 1)[None, :] + 0.5
        rr = np.arange(r0, r1 + 1)[:, None] + 0.5
        dx, dy = bx - ax, by - ay
        L2 = dx*dx + dy*dy
        if L2 < 1e-12:
            t = np.zeros((r1 - r0 + 1, c1 - c0 + 1), dtype=np.float32)
        else:
            t = ((cc - ax) * dx + (rr - ay) * dy) / L2
            t = np.clip(t, 0.0, 1.0)
        px = ax + t * dx; py = ay + t * dy
        d = np.hypot(cc - px, rr - py)
        Rline = Ra + t * (Rb - Ra)
        limline = np.maximum(0.55, Rline + 0.35)
        x = np.clip(1.0 - d / limline, 0.0, 1.0)
        np.maximum(prof[r0:r1+1, c0:c1+1], x*x*(3-2*x), out=prof[r0:r1+1, c0:c1+1])
    return prof

def contours(prof):
    # 与 v3 相同: 0.5 等值线上下岸
    m = prof >= 0.5
    top = np.full(COLS, np.nan); bot = np.full(COLS, np.nan)
    for c in range(COLS):
        col = np.nonzero(m[:, c])[0]
        if col.size: top[c], bot[c] = col[0], col[-1]
    return top, bot

def cusp_report(bank):
    # 与 v3 相同: |二阶差分|>=3 记尖点; near=拐角±6内, far=其余
    idx = np.nonzero(np.isfinite(bank))[0]
    if idx.size < 3: return 0, 0, 0.0, []
    v = bank[idx[0]:idx[-1] + 1]
    d = np.abs(np.diff(np.diff(v)))
    pos = (idx[0] + np.nonzero(d >= 3)[0] + 1).tolist()
    near = sum(1 for p in pos if any(abs(p - cc) <= 6 for cc in CORNERS))
    far = len(pos) - near
    return near, far, float(d.max()), pos[:8]

def write_png(path, rgb):
    # 与 v3 相同: 零依赖 PNG 写出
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
kapfD = kap_of(kapD, dense)
kapfS = kap_of(kapS, sparse)

variants = [
    ('A-dense-discs',      stamp_discs(dense,  lambda c, r: R),                            (120,120,120)),
    ('D-sparse-discs-now', stamp_discs(sparse, lambda c, r: R),                            (30,30,150)),
    ('G-capsules',         stamp_capsules(sparse, lambda c, r: R),                         (40,170,70)),
    ('G2-caps+curv',       stamp_capsules(sparse, lambda c, r: R * (1.0 + 0.20 * kapfS(c, r))), (230,140,40)),
]
GAP = 6
canvas = np.full((ROWS + 16, (COLS + GAP) * len(variants), 3), 255, dtype=np.uint8)
print(f'{"variant":20s} near(far6) far max  positions...')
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
    for cc in CORNERS:
        canvas[10:16, ox+cc] = (200, 30, 30)
out = os.path.join(OUT, 'fan-seam-trial4.png')
write_png(out, canvas)
print('PNG=' + out)