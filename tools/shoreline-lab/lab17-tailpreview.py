# -*- coding: utf-8 -*-
# lab17-tailpreview.py (2026-12-13): 尾巴(潜水面裙边)真盘预览 — 参数扫描+双指标+渲染
# 闸门判决(lab16): ws场无尾巴(stamped==water一格不差), 纯smax死; 尾巴=主线.
# 尾巴变换: T_0=水格水位, T_{k+1}=max(T_k, 邻max(T_k)-s), 迭代L次 = 距最近水源≤L格的
#   包络"水位-s*距离"(与Java盖章锥包络同义); 新水 = T>地形+0.5 的旱格.
# 双指标: 1D锚定拾取站点(与lab15同法, 基线24) + 包络站点(联合外轮廓, 视觉真身).
# 其余: 540缝闭合 / 裙边环带转化率 / NONE7江心洲淹没 / 环带mask中位(钉湖膜解码).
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

def dedup_sites(arrT, arrB, jj):
    n = len(arrT); raw = []
    for edge, arr in (('T', arrT), ('B', arrB)):
        d1 = np.diff(arr); k = 1
        while k < n - 1:
            if abs(d1[k]) >= 9:
                best = k; k2 = k
                while k2 < n - 1 and abs(d1[k2]) >= 9:
                    if abs(d1[k2]) > abs(d1[best]): best = k2
                    k2 += 1
                raw.append((int(jj[best+1]), edge, int(abs(d1[best]))))
                k = k2
            else: k += 1
    return raw

def env_series(wr, wpl, jjj, span=25):
    n = len(wpl); top = np.full(n, np.nan); bot = np.full(n, np.nan)
    for k in range(n):
        m = wpl[k]
        if m is None: continue
        rs = wr[int(jjj[k])]
        lo, hi = m[0]-span, m[1]+span
        ts = [r[0] for r in rs if r[1] >= lo and r[0] <= hi]
        es = [r[1] for r in rs if r[1] >= lo and r[0] <= hi]
        if ts: top[k] = min(ts); bot[k] = max(es)
    return top, bot

def dilate1(W):
    D = W.copy()
    D[1:, :] |= W[:-1, :]; D[:-1, :] |= W[1:, :]
    D[:, 1:] |= W[:, :-1]; D[:, :-1] |= W[:, 1:]
    D[1:, 1:] |= W[:-1, :-1]; D[1:, :-1] |= W[:-1, 1:]
    D[:-1, 1:] |= W[1:, :-1]; D[:-1, :-1] |= W[1:, 1:]
    return D

tl = sorted(glob.glob(os.path.join(CACHE, 'v31', 'tile-2048-halo-128', 'seed-' + SEEDHEX, '**', '*.tdh'), recursive=True))
target = next((p for p in tl if os.path.basename(p) == '-1_2.tdh'), tl[0])
tail5, elev, mask, ws = read_any(target)
oi, oj = tail5[0], tail5[1]
stamped = ws != SENT
wsm = np.where(stamped, ws, 0).astype(np.float64) / 8.0
water = stamped & (wsm > elev + 0.5)
corem = stamped & (mask >= 140)
cruns = [col_runs(corem, j) for j in range(2048)]
trs = multi_start(cruns); trs.sort(key=len, reverse=True)
trace = trs[0]
wruns = [col_runs(water, j) for j in range(2048)]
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
tw = np.array([p[0] if p else np.nan for p in wp], float)
bw = np.array([p[1] if p else np.nan for p in wp], float)
print('[0] n=%d oj=%d' % (n, oj))

# 基线双指标
s1d = dedup_sites(tw, bw, jj)
et, eb = env_series(wruns, wp, jj)
senv = dedup_sites(et, eb, jj)
print('[1] 基线: 1D拾取站点 %d | 包络站点 %d' % (len(s1d), len(senv)))
print('    1D: ' + ' '.join('x%d(%s%d)' % (oj+c, e, j) for (c, e, j) in sorted(s1d, key=lambda t: -t[2])[:12]))
print('    包络: ' + ' '.join('x%d(%s%d)' % (oj+c, e, j) for (c, e, j) in sorted(senv, key=lambda t: -t[2])[:12]))

# 基线缝普查(带身份)
gaps = []
for c in range(2048):
    idx = np.nonzero(water[:, c])[0]
    if idx.size < 2: continue
    brk = np.nonzero(np.diff(idx) > 1)[0]
    runs = np.split(idx, brk + 1)
    for a in range(len(runs) - 1):
        e1 = int(runs[a][-1]); s2 = int(runs[a+1][0]); g = s2 - e1 - 1
        if 1 <= g <= 6: gaps.append((c, e1, s2, g))
print('[2] 基线缝(宽1-6) %d 条' % len(gaps))

# 环带mask中位(钉湖膜解码: 若mask在旱环带持续~18-24, = 洪泛湖膜而非通道边缘)
prevr = water.copy(); prof = []
for d in range(1, 7):
    cur = dilate1(prevr); ring = cur & ~prevr
    if not ring.any(): break
    dm = mask[ring]
    dm = dm[dm > 0]
    prof.append('d%d:环%d格 mask>0占比%.1f%% 中位%d' % (d, int(ring.sum()), 100.0*float((mask[ring]>0).mean()), int(np.median(dm)) if dm.size else 0))
    prevr = cur
print('[3] 环带mask: ' + ' | '.join(prof))

# 尾巴变换
def tail_new(water_, wsm_, L, s):
    T = np.where(water_, wsm_, -np.inf).astype(np.float32)
    for _ in range(L):
        M = T.copy()
        M[1:, :] = np.maximum(M[1:, :], T[:-1, :]); M[:-1, :] = np.maximum(M[:-1, :], T[1:, :])
        M[:, 1:] = np.maximum(M[:, 1:], T[:, :-1]); M[:, :-1] = np.maximum(M[:, :-1], T[:, 1:])
        M[1:, 1:] = np.maximum(M[1:, 1:], T[:-1, :-1]); M[1:, :-1] = np.maximum(M[1:, :-1], T[:-1, 1:])
        M[:-1, 1:] = np.maximum(M[:-1, 1:], T[1:, :-1]); M[:-1, :-1] = np.maximum(M[:-1, :-1], T[1:, 1:])
        T = np.maximum(T, M - np.float32(s))
    return (~water_) & np.isfinite(T) & (T > elev + 0.5)

# 裙边环带转化率素材
rings = []
prevr = water.copy()
for d in range(1, 5):
    cur = dilate1(prevr); rings.append(cur & ~prevr); prevr = cur

# NONE 江心洲列
none_cols = [5373, 3739, 3682, 4769, 5463, 4863, 5494]

print('[4] 扫描 (L格 x s米/格): 新水格 | 缝格占比 | 环1-4转化% | 缝闭合 | 缝总数 | 1D站点 | 包络站点')
results = {}
for (L, s) in [(2,0.5),(2,1.0),(4,0.5),(4,0.75),(4,1.0),(6,0.5),(6,0.75),(6,1.0)]:
    neww = tail_new(water, wsm, L, s)
    w2 = water | neww
    nc = int(neww.sum())
    in_gap = int(neww[[e1+1 for (c,e1,s2,g) in gaps if False], 0].sum()) if False else 0
    # 缝闭合
    closed = sum(1 for (c, e1, s2, g) in gaps if w2[e1+1:s2, c].all())
    # 缝总数(1-6)
    tot = 0
    for c in range(2048):
        idx = np.nonzero(w2[:, c])[0]
        if idx.size < 2: continue
        brk = np.nonzero(np.diff(idx) > 1)[0]
        for b in brk:
            g = int(idx[b+1] - idx[b] - 1)
            if 1 <= g <= 6: tot += 1
    # 双指标
    wruns2 = [col_runs(w2, j) for j in range(2048)]
    wp2all = pick(wruns2, trace)
    wp2 = wp2all[i0:i1]
    t2 = np.array([p[0] if p else np.nan for p in wp2], float)
    b2 = np.array([p[1] if p else np.nan for p in wp2], float)
    n1d = len(dedup_sites(t2, b2, jj))
    e2t, e2b = env_series(wruns2, wp2, jj)
    nenv = len(dedup_sites(e2t, e2b, jj))
    conv = [100.0*float(neww[rg].mean()) for rg in rings]
    gapshare = 0.0
    gapmask = np.zeros_like(water)
    for (c, e1, s2, g) in gaps: gapmask[e1+1:s2, c] = True
    if gapmask.any(): gapshare = 100.0*float(neww[gapmask].mean())
    print('  L%dx%.2f: %6d | %5.1f%% | %s | %d/%d | %d | %d | %d' % (L, s, nc, gapshare,
          '/'.join('%.0f' % x for x in conv), closed, len(gaps), tot, n1d, nenv))
    results[(L, s)] = (neww, w2)

# 江心洲命运 @ L4 s0.75
neww = results[(4, 0.75)][0]; w2 = results[(4, 0.75)][1]
line = []
for x in none_cols:
    c = x - oj
    rb = col_runs(water, c); ra = col_runs(w2, c)
    line.append('x%d:%drun->%drun' % (x, len(rb), len(ra)))
print('[5] 江心洲 @L4s0.75: ' + ' '.join(line))

# ---------- 渲染 ----------
def render(tag, r0, r1, c0, c1, wold, wnew):
    print('--- %s 行[%d,%d] x[%d,%d] (#=现水 o=尾巴新水 .=旱) ---' % (tag, r0, r1, oj+c0, oj+c1))
    for r in range(r0, r1+1):
        row = []
        for c in range(c0, c1+1):
            row.append('#' if wold[r, c] else ('o' if wnew[r, c] else '.'))
        print('%4d %s' % (r, ''.join(row)))

print('[6] 渲染 @L4s0.75 (对比组 @L6s1.0 只渲 x5046):')
render('x5046聚簇', 332, 396, 1438, 1486, water, neww)
render('x5046聚簇@L6s1.0', 332, 396, 1438, 1486, water, results[(6, 1.0)][0])
render('x4470贴岸带', 629, 693, 862, 910, water, neww)
render('x3725双大河', 858, 910, 111, 171, water, neww)
render('x5096分离带', 290, 350, 1500, 1528, water, neww)
# 普通河段: cols 516-576 内主run居中60行
seg2 = (jj >= 516) & (jj <= 576)
ctr = float(np.nanmedian((tw[seg2] + bw[seg2]) / 2.0))
r0o = int(max(0, ctr - 30)); r1o = int(min(2047, ctr + 30))
render('普通河段', r0o, r1o, 516, 576, water, neww)