# -*- coding: utf-8 -*-
# lab10b-smax.py (2026-12-13): lab10 复盘 — k 量级修正 + 汇口几何修正 + 副作用与尺度研究
# lab10 教训: 场梯度|∇|≈1/(R+0.5)≈0.12/px, 圆化半径 fillet_px≈k/(4·|∇|) → k=0.05..0.1 只有 0.1-0.2px,
#   尖点不动是必然; k=0.2 的 7px 漂移+d2=8 疑=角前1px发丝间隙被填补→拾取提前跳上支流帽(待边缘序列验证)。
# 修正: (1)支流终点=主流中心线(lab10 支流1穿主带/支流2够不着=哑弹) (2)k 扫 0.4-1.0
#   (3)近距平行河(y=48, 干隙~5px)测走廊填补副作用 (4)尺度研究 R∈{4,8,16}(真显示半径=物理×K=30,
#   100+px, |∇|≈0.01/px, 固定k不可移植 → 若 fillet∝k·R 则 k 应按较小半径取比例κ)
#   (5)尖点列号+全线漂移位置+边缘序列打印+底边也测
# 设计定案(Java侧): riverId=顺流第一个"本支非最大累积入流"汇点(逆拓扑一次pass);
#   每格top-2槽(值,id) 同id硬max异id门控smax; k=0位级退化现状; k进config自播种。
import numpy as np, math

ROWS, COLS = 160, 520

def line_samples(c0, r0, c1, r1, step=0.2):
    d = math.hypot(c1-c0, r1-r0); m = max(1, int(math.ceil(d/step)))
    return [(c0+(c1-c0)*t/m, r0+(r1-r0)*t/m) for t in range(m+1)]

def stamp(samples, radius, out):
    # 单河自重叠硬max = 现状语义, 不动
    for (c, r) in samples:
        c0=max(0,int(c-radius-2)); c1=min(COLS-1,int(c+radius+2))
        r0=max(0,int(r-radius-2)); r1=min(ROWS-1,int(r+radius+2))
        if r1<r0 or c1<c0: continue
        rr=np.arange(r0,r1+1)[:,None]+0.5; cc=np.arange(c0,c1+1)[None,:]+0.5
        v = np.clip(1.0 - np.hypot(rr-r, cc-c)/(radius+0.5), 0.0, 1.0)
        np.maximum(out[r0:r1+1, c0:c1+1], v, out=out[r0:r1+1, c0:c1+1])

def smax(a, b, k):
    h = np.clip(0.5 + 0.5*(a-b)/k, 0.0, 1.0)
    return a*h + b*(1.0-h) + k*h*(1.0-h)

def gated_smax(A, B, k, eps=0.01):
    # 门控: 两场均>eps才smax, 否则硬max — 防无河区底值泄漏
    both = (A > eps) & (B > eps)
    return np.where(both, smax(A, B, k), np.maximum(A, B))

def edges(m, anchor=60):
    # 拾取含 anchor 的 run: 顶=run[0] 底=run[-1]
    top = np.full(m.shape[1], np.nan); bot = np.full(m.shape[1], np.nan)
    for c in range(m.shape[1]):
        idx = np.nonzero(m[:, c] > 0.5)[0]
        if idx.size == 0: continue
        brk = np.nonzero(np.diff(idx) > 1)[0]
        runs = np.split(idx, brk + 1)
        cand = [r for r in runs if r[0] <= anchor <= r[-1]]
        if cand: top[c], bot[c] = cand[0][0], cand[0][-1]
    return top, bot

def cusp_cols(b):
    d2 = np.abs(np.diff(np.diff(b)))  # NaN传播, NaN>=3 为 False
    cols = [int(x)+2 for x in np.nonzero(d2 >= 3)[0]]
    md = float(np.nanmax(d2)) if np.isfinite(d2).any() else 0.0
    return cols, md

def win_d2(b, lo, hi):
    seg = b[lo:hi]
    d2 = np.abs(np.diff(np.diff(seg)))
    return float(np.nanmax(d2)) if np.isfinite(d2).any() else 0.0

def scene(rm, r1, r2):
    A=np.zeros((ROWS,COLS)); T1=np.zeros((ROWS,COLS)); T2=np.zeros((ROWS,COLS))
    stamp(line_samples(120,60,460,60), rm, A)
    stamp(line_samples(280,6,388,60), r1, T1)    # 上方汇入, 终点=主流中心线
    stamp(line_samples(380,120,410,60), r2, T2)  # 下方汇入
    return A,T1,T2

A,T1,T2 = scene(8.0, 5.0, 4.0)
T3=np.zeros((ROWS,COLS)); stamp(line_samples(100,48,300,48), 5.0, T3)  # 近距平行河, 与主流干隙~5px
print('[场景] 主河y=60 R8 col120-460 | 支流1 (280,6)->(388,60) R5 | 支流2 (380,120)->(410,60) R4 | 平行河 y=48 R5 col100-300')
base = np.maximum(np.maximum(np.maximum(A,T1),T2),T3)
bt, bb = edges(base)
tc, tmd = cusp_cols(bt); bc, bmd = cusp_cols(bb)
print('[BASE] 顶尖点%d 列%s d2=%.1f | 底尖点%d 列%s d2=%.1f' % (len(tc), tc, tmd, len(bc), bc, bmd))
for k in (0.4, 0.6, 0.8, 1.0):
    m = gated_smax(gated_smax(gated_smax(A,T1,k),T2,k),T3,k)
    t, b = edges(m)
    tc, tmd = cusp_cols(t); bc, bmd = cusp_cols(b)
    sd = float(np.nanmax(np.abs(t[130:261]-bt[130:261])))
    dd = np.abs(t-bt); di = int(np.nanargmax(dd))
    gap = m[51:56, 100:301]
    leak = float(m[(A<=0)&(T1<=0)&(T2<=0)&(T3<=0)].max())
    print('[k=%.1f] 顶尖点%d 列%s d2=%.1f | 底尖点%d d2=%.1f | 汇口顶d2 %.1f 底d2 %.1f | 单河漂%.2f | 全线漂%.1f@col%d | 平行隙填%d格隙max%.2f | 泄漏%.4f' % (
        k, len(tc), tc[:6], tmd, len(bc), bmd, win_d2(t,360,401), win_d2(b,393,426), sd, float(np.nanmax(dd)), di, int((gap>=0.5).sum()), float(gap.max()), leak))
m6 = gated_smax(gated_smax(gated_smax(A,T1,0.6),T2,0.6),T3,0.6)
t6, b6 = edges(m6)
print('[顶边 cols365-400] base:', ' '.join('%d'%x for x in bt[365:401]))
print('[顶边 cols365-400] k0.6:', ' '.join('%d'%x for x in t6[365:401]))
print('[底边 cols390-425] base:', ' '.join('%d'%x for x in bb[390:426]))
print('[底边 cols390-425] k0.6:', ' '.join('%d'%x for x in b6[390:426]))
print('[尺度研究] fillet_px 理论≈k·(R+0.5)/4, 同k应∝R → 验证k是否需按半径归一')
for rm, r1, r2 in ((4.0,2.5,2.0), (16.0,10.0,8.0)):
    As,T1s,T2s = scene(rm, r1, r2)
    bs = np.maximum(np.maximum(As,T1s),T2s)
    bts, _ = edges(bs)
    tc0, tmd0 = cusp_cols(bts)
    line = 'R主%g 支%g/%g: BASE顶尖%d d2=%.1f |' % (rm, r1, r2, len(tc0), tmd0)
    for k in (0.4, 0.6, 0.8):
        ms = gated_smax(gated_smax(As,T1s,k),T2s,k)
        ts, _ = edges(ms)
        tck, tmdk = cusp_cols(ts)
        line += ' k%.1f:尖%d d2=%.1f |' % (k, len(tck), tmdk)
    print(line)