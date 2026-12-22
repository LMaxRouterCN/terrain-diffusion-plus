# -*- coding: utf-8 -*-
# lab10-smax.py (2026-12-13): 分治光滑并集(smax)合成验证 — 扇瓣修法算法层裁决
# 背景: 主源=汇流肩, 硬max并集包络在弧交点出棱角。修法=分治光滑并集:
#   同河内(自重叠)硬max保持现状(零膨胀), 异河间门控smax(两场均非零才smax,否则硬max)。
# 门控原因: 纯smax(A,0,k)在无河区生出k/4底值, 会污染waterMask>0(profile>=0.007)判据。
# smax不满足结合律(三河交汇顺序敏感), 偏差O(k)且三河共点稀有, 接受。
# 合成: 主河y=60 R=8 水平 | 支流1 (280,6)->(420,76) R=5 斜率~0.5 | 支流2 (380,150)->(430,80) R=4 下方汇入
# 量: 岸线(0.5等值线主run顶边)尖点数(d2>=3) / 汇口区最大|d2| / 单河区宽度漂移 / 底值泄漏
import numpy as np, math

ROWS, COLS = 160, 520

def line_samples(c0, r0, c1, r1, step=0.2):
    d = math.hypot(c1-c0, r1-r0); m = max(1, int(math.ceil(d/step)))
    return [(c0+(c1-c0)*k/m, r0+(r1-r0)*k/m) for k in range(m+1)]

def stamp(samples, radius, out):
    # 单河场: 同河自重叠硬max = 现状语义, 不动
    for (c, r) in samples:
        c0=max(0,int(c-radius-2)); c1=min(COLS-1,int(c+radius+2))
        r0=max(0,int(r-radius-2)); r1=min(ROWS-1,int(r+radius+2))
        if r1<r0 or c1<c0: continue
        rr=np.arange(r0,r1+1)[:,None]+0.5; cc=np.arange(c0,c1+1)[None,:]+0.5
        v = np.clip(1.0 - np.hypot(rr-r, cc-c)/(radius+0.5), 0.0, 1.0)  # 线性锥: 中心1 边缘0
        np.maximum(out[r0:r1+1, c0:c1+1], v, out=out[r0:r1+1, c0:c1+1])

def smax(a, b, k):
    h = np.clip(0.5 + 0.5*(a-b)/k, 0.0, 1.0)
    return a*h + b*(1.0-h) + k*h*(1.0-h)  # = -smin(-a,-b,k), >= max(a,b)

def gated_smax(A, B, k, eps=0.01):
    # 门控: 两场均>eps才smax, 否则硬max — 消除无河区底值泄漏
    both = (A > eps) & (B > eps)
    return np.where(both, smax(A, B, k), np.maximum(A, B))

def shore_top(m, anchor=60):
    t = np.full(m.shape[1], np.nan)
    for c in range(m.shape[1]):
        idx = np.nonzero(m[:, c] > 0.5)[0]
        if idx.size == 0: continue
        brk = np.nonzero(np.diff(idx) > 1)[0]
        runs = np.split(idx, brk + 1)
        cand = [r for r in runs if r[0] <= anchor <= r[-1]]
        t[c] = (cand[0] if cand else min(runs, key=lambda r: min(abs(r[0]-anchor), abs(r[-1]-anchor))))[0]
    return t

def cusps(b):
    b = b[np.isfinite(b)]
    if b.size < 3: return 0, 0.0
    d2 = np.abs(np.diff(np.diff(b)))
    return int((d2 >= 3).sum()), float(d2.max())

A = np.zeros((ROWS, COLS)); B = np.zeros((ROWS, COLS)); C = np.zeros((ROWS, COLS))
stamp(line_samples(120, 60, 460, 60), 8.0, A)
stamp(line_samples(280, 6, 420, 76), 5.0, B)
stamp(line_samples(380, 150, 430, 80), 4.0, C)
print('[几何] 主河 y=60 R=8 col120-460 | 支流1 (280,6)->(420,76) R=5 | 支流2 (380,150)->(430,80) R=4')

base = np.maximum(np.maximum(A, B), C)  # 现状: 全硬max
tb = shore_top(base)
nb, mb = cusps(tb)
print('[BASELINE 硬max] 尖点 %d | 全线最大|d2| %.1f' % (nb, mb))

for k in (0.05, 0.1, 0.2):
    div = gated_smax(gated_smax(A, B, k), C, k)  # 增量合并两次(非结合, 看实际偏差)
    td = shore_top(div)
    nd, md = cusps(td)
    # 单河区宽度漂移: 支流影响区外的主河段 (col130-260, 支流1约从col270起影响)
    drift = np.nanmax(np.abs(td - tb))
    seg = slice(130, 260)
    seg_drift = np.nanmax(np.abs(td[seg] - tb[seg]))
    leak = float(div[(A <= 0) & (B <= 0) & (C <= 0)].max())
    leak2 = float(div[(A == 0) & (B == 0) & (C == 0)].max())
    # 汇口1区(支流1与主河交点附近)最大|d2|
    j1 = slice(280, 340)
    md1 = float(np.abs(np.diff(np.diff(td[j1]))).max())
    print('[DIVIDED k=%.2f] 尖点 %d | 全线最大|d2| %.1f | 汇口1区|d2| %.1f | 单河区漂移 %.2f | 全线漂移 %.2f | 底值(三场均0区) %.5f' % (k, nd, md, md1, seg_drift, drift, leak2))