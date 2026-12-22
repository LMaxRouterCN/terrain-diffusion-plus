# -*- coding: utf-8 -*-
# lab9a-maskedge.py (2026-12-13): mask>0 边(游戏可见岸候选)粘滞拾取尖点基线
# 背景: lab8 定案足印级机制=汇流肩(WIDTH 97%); 但可见岸是哪条边未定:
#   water边(ws>elev+0.5, 137尖点, lab一直量的) vs mask边(waterMask>0, 初测33尖点)。
#   encodeWaterMask: mask>0 <=> profile >= ~0.007 => mask边=足印边按比例内缩(~6%半径),
#   小碎片可能整个消失(run结构变化)。
# 测: 同一water迹锚, mask runs 粘滞拾取, 尖点统计+宽跳分类+内缩分布+大小分层+位置交集。
import numpy as np, struct, os, glob

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
SEEDHEX = 'fa21cf3b2db81b9'
N = 2048 * 2048; SENT = -32768

def read_any(path):
    hlen = os.path.getsize(path) - 8 * N
    with open(path, 'rb') as f:
        h = f.read(hlen)
        f.seek(hlen);       elev = np.fromfile(f, '>i2', N).reshape(2048, 2048)
        f.seek(hlen + 4*N); mask = np.fromfile(f, np.uint8, N).reshape(2048, 2048)
        f.seek(hlen + 5*N); ws   = np.fromfile(f, '>i2', N).reshape(2048, 2048)
    return struct.unpack('>5i', h[hlen-20:hlen]), elev, mask, ws

def col_runs(m, j):
    idx = np.nonzero(m[:, j])[0]
    if idx.size == 0: return []
    brk = np.nonzero(np.diff(idx) > 1)[0]
    return [(int(s[0]), int(s[-1])) for s in np.split(idx, brk + 1)]

def multi_start(core_runs):
    visited = set(); traces = []
    def walk(j0, s0, e0, d):
        path = [(j0, s0, e0)]; j = j0 + d
        while 0 <= j < 2048:
            ps, pe = path[-1][1], path[-1][2]
            best, bov = None, 0
            for (s2, e2) in core_runs[j]:
                ov = min(pe, e2) - max(ps, s2) + 1
                if ov > bov: bov, best = ov, (s2, e2)
            if best is None: break
            if abs((best[0]+best[1])-(ps+pe))/2.0 > max(30.0, 0.6*(pe-ps+1)): break
            path.append((j, best[0], best[1])); j += d
        return path
    for j in range(2048):
        if j in visited or not core_runs[j]: continue
        s0, e0 = max(core_runs[j], key=lambda r: r[1]-r[0])
        R = walk(j, s0, e0, +1); L = walk(j, s0, e0, -1)
        traces.append(L[::-1][1:] + R)
        visited.update(p[0] for p in traces[-1])
    return traces

def pick(runs, trace):
    out = []
    for (j, cs, ce) in trace:
        bb, bov = None, 0
        for (s2, e2) in runs[j]:
            ov = min(ce, e2) - max(cs, s2) + 1
            if ov > bov: bov, bb = ov, (s2, e2)
        out.append(bb)
    return out

def sticky(runs, anchor, jj):
    out = [anchor]
    for k in range(1, len(jj)):
        prev = out[-1]; rj = runs[int(jj[k])]
        if not rj: out.append(prev); continue
        cands = [r for r in rj if min(r[1], prev[1]) >= max(r[0], prev[0])]
        if not cands: cands = [r for r in rj if min(abs(r[0]-prev[0]), abs(r[1]-prev[1])) <= 6]
        if not cands: cands = rj
        pc = (prev[0]+prev[1])/2.0
        out.append(min(cands, key=lambda r: abs((r[0]+r[1])/2.0 - pc)))
    return out

def cusps(b):
    d2 = np.abs(np.diff(np.diff(np.asarray(b, float))))
    return np.nonzero(np.isfinite(d2) & (d2 >= 3))[0]

tl = sorted(glob.glob(os.path.join(CACHE, 'v31', 'tile-2048-halo-128', 'seed-' + SEEDHEX, '**', '*.tdh'), recursive=True))
target = next((p for p in tl if os.path.basename(p) == '-1_2.tdh'), tl[0])
tail5, elev, mask, ws = read_any(target)
stamped = ws != SENT
wsm = np.where(stamped, ws, 0).astype(np.float64) / 8.0
water = stamped & (wsm > elev + 0.5)
core = stamped & (mask >= 140)
mkpos = mask > 0

cruns = [col_runs(core, j) for j in range(2048)]
trs = multi_start(cruns); trs.sort(key=len, reverse=True)
trace = trs[0]
wruns = [col_runs(water, j) for j in range(2048)]
mruns = [col_runs(mkpos, j) for j in range(2048)]
wpAll = pick(wruns, trace)
i = 0; seg = (0, 0)
while i < len(wpAll):
    if wpAll[i] is None: i += 1; continue
    k = i
    while k < len(wpAll) and wpAll[k] is not None: k += 1
    if k - i > seg[1] - seg[0]: seg = (i, k)
    i = k
i0, i1 = seg; n = i1 - i0
jj = np.array([trace[k][0] for k in range(i0, i1)])
wp = wpAll[i0:i1]
tw = np.array([p[0] for p in wp], float); bw = np.array([p[1] for p in wp], float)

j0 = int(jj[0]); pk0 = wp[0]
anchor = None; bov = 0
for r in mruns[j0]:
    ov = min(pk0[1], r[1]) - max(pk0[0], r[0]) + 1
    if ov > bov: bov, anchor = ov, r
if anchor is None: anchor = mruns[j0][0] if mruns[j0] else pk0
mp = sticky(mruns, anchor, jj)
tm = np.array([p[0] for p in mp], float); bm = np.array([p[1] for p in mp], float)
ctm, cbm = cusps(tm), cusps(bm)
ctw, cbw = cusps(tw), cusps(bw)
inset_t = tw - tm; inset_b = bm - bw
print('n=%d' % n)
print('[尖点] water 顶%d 底%d | mask 顶%d 底%d' % (len(ctw), len(cbw), len(ctm), len(cbm)))
print('[内缩px] 顶: 中位%.1f P90 %.1f 最大%.1f | 底: 中位%.1f P90 %.1f 最大%.1f' % (
    float(np.median(inset_t)), float(np.percentile(inset_t, 90)), float(np.max(inset_t)),
    float(np.median(inset_b)), float(np.percentile(inset_b, 90)), float(np.max(inset_b))))
width_m = bm - tm + 1
wj = set(k for k in range(1, n) if abs(width_m[k] - width_m[k-1]) >= 3)
def wfrac(cl):
    if not len(cl): return 0, 0
    w = sum(1 for i2 in cl if any(k in wj for k in range(max(0, i2-1), min(n-1, i2+3)+1)))
    return w, len(cl) - w
wt_, wo_ = wfrac(ctm); wb_, wo2_ = wfrac(cbm)
print('[mask边分类] 顶 WIDTH %d OTHER %d | 底 WIDTH %d OTHER %d | 宽跳列%d' % (wt_, wo_, wb_, wo2_, len(wj)))
d1t = np.diff(tm); d1b = np.diff(bm)
def split(c, d1):
    if not len(c): return '无'
    jarr = np.array([max(abs(d1[min(int(x)+1, len(d1)-1)]), abs(d1[min(int(x)+2, len(d1)-1)])) for x in c])
    return '大(|d1|>=4)%d 小%d' % (int((jarr >= 4).sum()), int((jarr < 4).sum()))
print('[mask边大小] 顶: %s | 底: %s' % (split(ctm, d1t), split(cbm, d1b)))
def pos(c): return set(int(jj[min(int(x)+2, n-1)]) for x in c)
print('[位置交集] mask顶∩水顶 %d/%d | mask底∩水底 %d/%d' % (
    len(pos(ctm) & pos(ctw)), len(pos(ctw)), len(pos(cbm) & pos(cbw)), len(pos(cbw))))