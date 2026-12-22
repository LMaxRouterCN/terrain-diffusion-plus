# -*- coding: utf-8 -*-
# lab18-conservation.py (2026-12-13 v4): C2(显示层斜穿汇口)合成验证
# v3判决: C1(半径衰减)死刑 — 急拐斜率4.0→5-9全劣化, 细线急扎, 机制=衰减一刀切
#   (台面段削台阶好+下潜段与中心下潜叠加坏, 总下潜量不变坡压更短弧长)
# C2: 支流显示中心线走廊末端提前弯出, hermite斜入主河, 支流全宽汇入(不衰减),
#     宽度守恒由主河下游自动加宽吃下 — 案卷"斜穿=角+短回坡=正常汇口(x3725型)"
# 合成: 平行段(300,58)->(405,63) + hermite((405,63)切向(1,0))->((437,80)切向(1,0))
# 对照: 基线(现状急拐) + C1(N=6,f=0)(已知最不差)
import numpy as np, math

ROWS, COLS = 160, 520
MAIN_R, TRIB_R = 8.0, 5.0
R_OUT = MAIN_R * (1.0 + (TRIB_R / MAIN_R) ** 2.5) ** 0.4  # 8.91
CONFL_COL = 437.0  # C2显示汇点

def hermite(p0, m0, p1, m1, t):
    t2 = t * t; t3 = t2 * t
    return (2.0*t3 - 3.0*t2 + 1.0)*p0 + (t3 - 2.0*t2 + t)*m0 + (-2.0*t3 + 3.0*t2)*p1 + (t3 - t2)*m1

def trib_pts_c1(N, f_min):
    # C1: 现状几何(急拐425->430) + 半径衰减
    seg = [(300.0, 58.0), (400.0, 63.0), (425.0, 63.0), (430.0, 80.0)][::-1]
    ramp_len = N * TRIB_R
    pts = []; acc = 0.0
    for i in range(len(seg) - 1):
        L = math.hypot(seg[i+1][0] - seg[i][0], seg[i+1][1] - seg[i][1])
        m = max(1, int(math.ceil(L / 0.2)))
        for k in range(m + 1):
            t = k / float(m)
            c = seg[i][0] + (seg[i+1][0] - seg[i][0]) * t
            r = seg[i][1] + (seg[i+1][1] - seg[i][1]) * t
            d = acc + L * t
            if ramp_len > 0.0 and d <= ramp_len:
                R = TRIB_R * (f_min + (1.0 - f_min) * min(1.0, d / ramp_len))
            else:
                R = TRIB_R
            pts.append((c, r, R))
        acc += L
    return pts

def trib_pts_c2():
    # C2: 平行段到col405 + hermite弯入主河(端切向: 起点沿走廊, 终点沿主河), 全宽
    pts = []
    seg = [(300.0, 58.0), (400.0, 63.0), (405.0, 63.0)]
    for i in range(len(seg) - 1):
        L = math.hypot(seg[i+1][0] - seg[i][0], seg[i+1][1] - seg[i][1])
        m = max(1, int(math.ceil(L / 0.2)))
        for k in range(m + 1):
            t = k / float(m)
            c = seg[i][0] + (seg[i+1][0] - seg[i][0]) * t
            r = seg[i][1] + (seg[i+1][1] - seg[i][1]) * t
            pts.append((c, r, TRIB_R))
    # 弯入段: p0=(405,63) t0=(1,0); p1=(437,80) t1=(1,0); 参数弧长近似34列
    p0c, p0r = 405.0, 63.0
    p1c, p1r = 437.0, 80.0
    T = 34.0
    n = max(2, int(T / 0.2))
    for k in range(1, n + 1):
        t = k / float(n)
        c = hermite(p0c, T, p1c, T, t)
        r = hermite(p0r, 0.0, p1r, 0.0, t)
        pts.append((c, r, TRIB_R))
    return pts

def main_radius_at(c):
    if c <= CONFL_COL: return MAIN_R
    return MAIN_R + (R_OUT - MAIN_R) * min(1.0, (c - CONFL_COL) / 5.0)

def main_pts():
    pts = []
    c = 60.0
    while c <= 460.0:
        pts.append((c, 80.0, main_radius_at(c)))
        c += 0.2
    return pts

def stamp_line(field, pts):
    for (c0, r0, R) in pts:
        if R <= 0.05: continue
        c1 = max(0, int(c0 - R - 2)); c2 = min(COLS - 1, int(c0 + R + 2))
        r1 = max(0, int(r0 - R - 2)); r2 = min(ROWS - 1, int(r0 + R + 2))
        if r2 < r1 or c2 < c1: continue
        rr = np.arange(r1, r2 + 1)[:, None] + 0.5
        cc = np.arange(c1, c2 + 1)[None, :] + 0.5
        v = np.clip(1.0 - np.hypot(rr - r0, cc - c0) / (R + 0.5), 0.0, 1.0)
        np.maximum(field[r1:r2+1, c1:c2+1], v, out=field[r1:r2+1, c1:c2+1])

def union_top(field, lo, hi):
    out = np.full(hi - lo + 1, np.nan)
    for c in range(lo, hi + 1):
        idx = np.nonzero(field[:, c] > 0.5)[0]
        out[c - lo] = idx[0] if idx.size else np.nan
    return out

def sites(b, lo, thr=3):
    d1 = np.diff(b); s = []; k = 1
    while k < len(d1):
        if abs(d1[k]) >= thr:
            best = k; k2 = k
            while k2 < len(d1) and abs(d1[k2]) >= thr:
                if abs(d1[k2]) > abs(d1[best]): best = k2
                k2 += 1
            s.append((lo + best + 1, int(abs(d1[best]))))
            k = k2
        else:
            k += 1
    return s

def zone_slope(b, lo, c0, c1):
    seg = b[c0 - lo : c1 - lo + 1]
    seg = seg[np.isfinite(seg)]
    if seg.size < 2: return 0.0
    return float(np.abs(np.diff(seg)).max())

def build(trib_pts):
    F = np.zeros((ROWS, COLS))
    stamp_line(F, main_pts())
    stamp_line(F, trib_pts)
    return F

print('[几何v4] 主河R8 y80 | C2: 支流平行段到col405 + hermite斜入((405,63)->(437,80), 端切向顺河) 全宽R5 | 主河加宽col437起->R_out %.2f' % R_OUT)
print('[分区] 斜穿区 col405-437 (C2核心) | 急拐区 col425-434 (C1/基线病灶) | 站点阈值3')

base = build(trib_pts_c1(0, 1.0))
tb = union_top(base, 240, 470)
sb = sites(tb, 240)
print('[基线 现状] 站点 %d: %s | 斜穿区max %.1f | 急拐区max %.1f' % (
    len(sb), ' '.join('col%d(%d)' % x for x in sb),
    zone_slope(tb, 240, 405, 437), zone_slope(tb, 240, 425, 434)))

c1 = build(trib_pts_c1(6, 0.0))
t1 = union_top(c1, 240, 470)
s1 = sites(t1, 240)
print('[C1(N=6)对照] 站点 %d: %s | 斜穿区max %.1f | 急拐区max %.1f' % (
    len(s1), ' '.join('col%d(%d)' % x for x in s1),
    zone_slope(t1, 240, 405, 437), zone_slope(t1, 240, 425, 434)))

c2 = build(trib_pts_c2())
t2 = union_top(c2, 240, 470)
s2 = sites(t2, 240)
w450 = int((c2[:, 450] > 0.5).sum())
print('[C2 斜穿] 站点 %d: %s | 斜穿区max %.1f | 急拐区max %.1f | 下游带宽 col450=%d' % (
    len(s2), ' '.join('col%d(%d)' % x for x in s2),
    zone_slope(t2, 240, 405, 437), zone_slope(t2, 240, 425, 434), w450))

# 斜穿段逐列顶边剖面(平滑度直读)
prof = ' '.join('%d:%.0f' % (c, t2[c-240]) for c in range(405, 438, 2))
print('[C2 斜穿段顶边剖面] ' + prof)

def render(tag, F, r0, r1, c0, c1):
    print('--- %s 行[%d,%d] 列[%d,%d] (#=水) ---' % (tag, r0, r1, c0, c1))
    for r in range(r0, r1 + 1):
        print('%4d %s' % (r, ''.join('#' if F[r, c] > 0.5 else '.' for c in range(c0, c1 + 1))))

print()
render('基线(现状) 走廊+急拐+汇口', base, 52, 96, 400, 450)
render('C2 斜穿 走廊+斜穿+汇口', c2, 52, 96, 400, 450)
render('C1(N=6)对照 急拐区', c1, 52, 96, 400, 450)
render('C2 下游(加宽)', c2, 60, 100, 440, 470)
