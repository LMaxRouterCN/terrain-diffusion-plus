# -*- coding: utf-8 -*-
# lab11-taper.py (2026-12-13): 楔形河口验证 — 圆头鼓包的治法
# lab10c 判决: 三融合算子全跳变(base 6/smax 8/sum 9, 垂直支流全 37px), 死因:
#   跳变=列拾取把"支流带并入主河带"瞬间投影成一维突变; 粘连后爬升段=支流岸线(tan26.6°=0.5/列吻合), 正常;
#   病灶=支流末端圆盘在主河岸外的圆弧鼓包(比现实Y分叉多一块水), K=30放大后巨大.
# 治法: 支流最后 taper_len*R 段半径线性收窄到 0 = 楔形河口. 楔尖碰主河岸, 岸线=直线相交
#   (主河岸->楔边->支流岸), 转折角≈入射角≈现实 Y 分叉. 主河全长不收窄, taper=0 回退现状.
# 场景: 主河y60 R8 + 上支(280,6)->(388,60)R5 26.6度 + 下支(380,120)->(410,60)R4
#        + 垂直支(440,20)->(440,57)R3.5 90度
# 量: 尖点/d2 / 分汊段顶边序列(应平滑爬升=tan入射角) / V支流鼓包面积(岸外水格数削减)
import numpy as np, math

ROWS, COLS = 160, 520

def line_samples(c0, r0, c1, r1, step=0.2):
    d = math.hypot(c1-c0, r1-r0); m = max(1, int(math.ceil(d/step)))
    return [(c0+(c1-c0)*t/m, r0+(r1-r0)*t/m) for t in range(m+1)]

def stamp_disk(c, r, rad, out):
    c0i=max(0,int(c-rad-2)); c1i=min(COLS-1,int(c+rad+2))
    r0i=max(0,int(r-rad-2)); r1i=min(ROWS-1,int(r+rad+2))
    if r1i<r0i or c1i<c0i: return
    rr=np.arange(r0i,r1i+1)[:,None]+0.5; cc=np.arange(c0i,c1i+1)[None,:]+0.5
    v = np.clip(1.0 - np.hypot(rr-r, cc-c)/(rad+0.5), 0.0, 1.0)
    np.maximum(out[r0i:r1i+1, c0i:c1i+1], v, out=out[r0i:r1i+1, c0i:c1i+1])

def stamp_main(samples, radius, out):
    # 主河/无汇河: 不 taper
    for (c, r) in samples: stamp_disk(c, r, radius, out)

def stamp_tapered(samples, radius, out, taper_len):
    # 支流: 最后 taper_len*radius 像素半径线性收窄到 0 (楔形河口)
    n = len(samples)
    for i, (c, r) in enumerate(samples):
        d = (n - 1 - i) * 0.2  # 距链尾(汇点)沿链距离
        factor = 1.0 if taper_len <= 0 else min(1.0, d / (taper_len * radius))
        stamp_disk(c, r, radius * max(factor, 0.02), out)

def edges(m, anchor=60):
    top = np.full(m.shape[1], np.nan); bot = np.full(m.shape[1], np.nan)
    for c in range(m.shape[1]):
        idx = np.nonzero(m[:, c] > 0.5)[0]
        if idx.size == 0: continue
        brk = np.nonzero(np.diff(idx) > 1)[0]
        runs = np.split(idx, brk + 1)
        cand = [r for r in runs if r[0] <= anchor <= r[-1]]
        if cand: top[c], bot[c] = cand[0][0], cand[0][-1]
    return top, bot

def cusps(e):
    d2 = np.abs(np.diff(np.diff(e)))
    cols = [int(x)+2 for x in np.nonzero(d2 >= 3)[0]]
    md = float(np.nanmax(d2)) if np.isfinite(d2).any() else 0.0
    return cols, md

MS = line_samples(120,60,460,60)
T1S = line_samples(280,6,388,60)
T2S = line_samples(380,120,410,60)
VS = line_samples(440,20,440,57)
print('[场景] 主河y60R8 | 上支R5 26.6度 | 下支R4 44度 | 垂直支R3.5 @col440')

for tl in (0.0, 1.5, 3.0, 4.5):
    M=np.zeros((ROWS,COLS)); stamp_main(MS, 8.0, M)
    A=np.zeros((ROWS,COLS)); stamp_tapered(T1S, 5.0, A, tl)
    B=np.zeros((ROWS,COLS)); stamp_tapered(T2S, 4.0, B, tl)
    V=np.zeros((ROWS,COLS)); stamp_tapered(VS, 3.5, V, tl)
    m = np.maximum(np.maximum(np.maximum(M,A),B),V)
    t, b = edges(m)
    tc, tmd = cusps(t); bc, bmd = cusps(b)
    # V支流鼓包: col432-448, r<56 区水格数
    vb = int(((V[0:56, 432:449] > 0.5) | (m[0:56, 432:449] > 0.5)).sum())
    print('[taper=%.1fR] 顶尖%d 列%s d2=%.1f | 底尖%d d2=%.1f | V支流岸外水格 %d' % (
        tl, len(tc), tc[:8], tmd, len(bc), bmd, vb))

# 序列对比: 分汊段 + V支流段
for tl in (0.0, 3.0):
    M=np.zeros((ROWS,COLS)); stamp_main(MS, 8.0, M)
    A=np.zeros((ROWS,COLS)); stamp_tapered(T1S, 5.0, A, tl)
    B=np.zeros((ROWS,COLS)); stamp_tapered(T2S, 4.0, B, tl)
    V=np.zeros((ROWS,COLS)); stamp_tapered(VS, 3.5, V, tl)
    t, b = edges(np.maximum(np.maximum(np.maximum(M,A),B),V))
    print('[上支分汊顶边 cols364-400 taper=%.1f]' % tl, ' '.join('%d'%x for x in t[364:401]))
    print('[V支流顶边  cols432-452 taper=%.1f]' % tl, ' '.join('%d'%x for x in t[432:453]))

# 下支分汊段(底边)
for tl in (0.0, 3.0):
    M=np.zeros((ROWS,COLS)); stamp_main(MS, 8.0, M)
    A=np.zeros((ROWS,COLS)); stamp_tapered(T1S, 5.0, A, tl)
    B=np.zeros((ROWS,COLS)); stamp_tapered(T2S, 4.0, B, tl)
    V=np.zeros((ROWS,COLS)); stamp_tapered(VS, 3.5, V, tl)
    t, b = edges(np.maximum(np.maximum(np.maximum(M,A),B),V))
    print('[下支分汊底边 cols390-428 taper=%.1f]' % tl, ' '.join('%d'%x for x in b[390:429]))