# -*- coding: utf-8 -*-
# lab18-detect.py (2026-12-14): C2检测逻辑meander噪声验证 — Java pass检测镜像(Java前最后一道门)
# 门控演进: 斜率门(上轮)有洞 — meander部分周期出假坡度(40格窗盖1.3周期, A=2格拟出0.3假斜率)误杀走廊
#   -> 首跨门: d(k)中值平滑(窗7)后自汇点向上游找首个>=0.85*Delta0的k为s*; s*<=10=急拐(FUSED), >10=斜进(skip)
#   免疫原理: 走廊dip全发生在首跨之后, 动不了s*
# 设计修正(lab写出时揪出): 主河窗口±40不够d[15:60]量程(链走60格主河覆盖不到) -> 上游80+下游40
# 场景A: 走廊+急拐(主A=2/λ=40, 支A=1.5/λ=30+7列相位差, Δ=16真值, 潜5格) -> 应FUSED + 端到端
# 场景B: 斜进(100列线性逼近) -> 应skip
# 场景C: 窄走廊Δ=8潜4格+同噪声 -> 应FUSED(边界)
import numpy as np, math

def main_y(c):
    return 80.0 + 2.0*math.sin(2.0*math.pi*c/40.0)

def main_window(confl, up=80, down=40, step=0.5):
    pts = []
    c = confl - up
    while c <= confl + down:
        pts.append((c, main_y(c)))
        c += step
    return pts

def chain_corridor(confl, delta, dive, meand=1.5, lam=30.0, shift=7.0, maxlen=160):
    # k=0=汇点(主河上); 潜段k<=dive从汇点线性到走廊端, 其后走廊(相位差shift跟主河不对齐=对抗性)
    pts = [(confl, main_y(confl))]
    for k in range(1, maxlen + 1):
        col = confl - k
        corridor = main_y(col + shift) - delta + meand*math.sin(2.0*math.pi*col/lam + 1.3)
        if k <= dive:
            frac = k/float(dive)
            y = main_y(confl)*(1.0 - frac) + corridor*frac
        else:
            y = corridor
        pts.append((col, y))
    return pts

def chain_oblique(confl, delta, length=100, meand=1.2, lam=35.0, shift=7.0, maxlen=160):
    pts = [(confl, main_y(confl))]
    for k in range(1, maxlen + 1):
        col = confl - k
        d = delta*min(1.0, (confl - col)/float(length)) + meand*math.sin(2.0*math.pi*col/lam)
        pts.append((col, main_y(col + shift) - d))
    return pts

def median_filter(v, w=7):
    n = len(v); h = w//2; out = v.copy()
    for i in range(n):
        out[i] = np.median(v[max(0, i-h):min(n, i+h+1)])
    return out

def detect(chain, main_pts):
    # Java镜像: K门/首跨门/plateau sanity
    K = min(160, len(chain)-1)
    if K < 30:
        return None, 'skip: 链短K=%d' % K
    d = np.array([min(math.hypot(cx-px, cy-py) for (px, py) in main_pts) for (cx, cy) in chain[:K+1]])
    d = median_filter(d, 7)
    d0 = float(np.median(d[15:min(K, 60)+1]))
    s_star = None
    for k in range(K+1):
        if d[k] >= 0.85*d0:
            s_star = k; break
    if s_star is None:
        return None, 'skip: 无跨越'
    if s_star > 10:
        return None, 'skip: 斜进(s*=%d>10)' % s_star
    a = s_star + 6; b = min(K+1, a+12)
    if a >= K+1:
        return None, 'skip: plateau窗越界'
    pm = float(np.median(d[a:b]))
    if pm < 0.8*d0:
        return None, 'skip: plateau不实(%.1f<0.8*%.1f)' % (pm, d0)
    return (d0, s_star), 'FUSED: DeltaEst=%.1f s*=%d' % (d0, s_star)

def hermite(p0, m0, p1, m1, t):
    t2 = t*t; t3 = t2*t
    return ((2*t3-3*t2+1)*p0 + (t3-2*t2+t)*m0 + (-2*t3+3*t2)*p1 + (t3-t2)*m1)

def reshape_chain(chain, confl, d0, s_star, theta_deg=30.0):
    # A点 = s* + Delta/tan(theta) 上游; hermite(A处链切向*弦长 -> 汇点, 主河切向*弦长), 均匀t按格index
    iA = int(round(s_star + d0/math.tan(math.radians(theta_deg))))
    iA = min(iA, len(chain)-1)
    if iA <= s_star + 2:
        iA = min(len(chain)-1, int(s_star) + 3)
    (ax, ay) = chain[iA]
    (bx, by) = chain[min(len(chain)-1, iA+2)]
    tax, tay = ax-bx, ay-by  # iA+2在下游侧 -> 差分指向汇点(下游), hermite沿s增方向
    tl = math.hypot(tax, tay) or 1.0
    tax, tay = tax/tl, tay/tl
    tmx, tmy = 2.0, main_y(confl+1)-main_y(confl-1)
    tl2 = math.hypot(tmx, tmy) or 1.0
    tmx, tmy = tmx/tl2, tmy/tl2
    (mx, my) = (float(confl), main_y(confl))
    chord = math.hypot(mx-ax, my-ay)
    m0x, m0y = tax*chord, tay*chord
    m1x, m1y = tmx*chord, tmy*chord
    out = list(chain)
    for i in range(0, iA+1):
        s = (iA - i)/float(iA)
        out[i] = (hermite(ax, m0x, mx, m1x, s), hermite(ay, m0y, my, m1y, s))
    return out, iA

ROWS, COLS = 140, 560

def stamp(field, pts, R):
    for (cx, cy) in pts:
        x0 = max(0, int(cx-R-2)); x1 = min(COLS-1, int(cx+R+2))
        y0 = max(0, int(cy-R-2)); y1 = min(ROWS-1, int(cy+R+2))
        if y1 < y0 or x1 < x0: continue
        rr = np.arange(y0, y1+1)[:, None]+0.5
        cc = np.arange(x0, x1+1)[None, :]+0.5
        v = np.clip(1.0-np.hypot(rr-cy, cc-cx)/(R+0.5), 0.0, 1.0)
        np.maximum(field[y0:y1+1, x0:x1+1], v, out=field[y0:y1+1, x0:x1+1])

def main_poly(c0=200, c1=500, step=0.5):
    pts = []
    c = c0
    while c <= c1:
        pts.append((c, main_y(c)))
        c += step
    return pts

def union_top(field, lo, hi):
    top = np.full(hi-lo+1, np.nan)
    for c in range(lo, hi+1):
        idx = np.nonzero(field[:, c] > 0.5)[0]
        if idx.size: top[c-lo] = idx[0]
    return top

def sites(b, lo, thr=3):
    d1 = np.diff(b); s = []; k = 1
    while k < len(d1):
        if abs(d1[k]) >= thr:
            best = k; k2 = k
            while k2 < len(d1) and abs(d1[k2]) >= thr:
                if abs(d1[k2]) > abs(d1[best]): best = k2
                k2 += 1
            s.append((lo+best+1, int(abs(d1[best])))); k = k2
        else: k += 1
    return s

CONFL = 430
mw = main_window(CONFL)

print('[场景A] 走廊Delta=16真值 潜%d格 主A=2/40 支A=1.5/30+相位差7' % 5)
chA = chain_corridor(CONFL, 16.0, 5)
resA, msgA = detect(chA, mw)
print('  检测: %s (期望 FUSED, DeltaEst~16+-1.5, s*~5+-2)' % msgA)

print('[场景B] 斜进100列线性逼近')
chB = chain_oblique(CONFL, 16.0)
resB, msgB = detect(chB, mw)
print('  检测: %s (期望 skip斜进)' % msgB)

print('[场景C] 窄走廊Delta=8真值 潜4格')
chC = chain_corridor(CONFL, 8.0, 4)
resC, msgC = detect(chC, mw)
print('  检测: %s (期望 FUSED, 边界)' % msgC)

if resA:
    d0, s_star = resA
    rch, iA = reshape_chain(chA, CONFL, d0, s_star)
    base = np.zeros((ROWS, COLS)); fix = np.zeros((ROWS, COLS))
    stamp(base, main_poly(), 8.0); stamp(base, chA, 5.0)
    stamp(fix, main_poly(), 8.0); stamp(fix, rch, 5.0)
    tb = union_top(base, 250, 470); tf = union_top(fix, 250, 470)
    sb = sites(tb, 250); sf = sites(tf, 250)
    print('[端到端A] iA=%d | 基线站点 %d: %s' % (iA, len(sb), ' '.join('col%d(%d)' % x for x in sb)))
    print('          | 重排站点 %d: %s' % (len(sf), ' '.join('col%d(%d)' % x for x in sf)))
    zone = tf[CONFL-45-250:CONFL-250+1]
    zm = float(np.abs(np.diff(zone[np.isfinite(zone)])).max()) if np.isfinite(zone).sum() > 1 else 0.0
    print('          | 斜穿区(col385-430)max斜率 %.1f (期望<=1.5)' % zm)

