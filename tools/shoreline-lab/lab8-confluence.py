# -*- coding: utf-8 -*-
# lab8-confluence.py (2026-12-13): 137尖点机制裁决 — 汇流肩 vs 换轨 vs 包络自折
# lab7定案: 盘上水≡盖章足印(带内stamped∧¬water=0) → 岸=足印包络边, elev量化不决定岸位置;
#   water边与stamped边尖点位置97%同列, mask>0(物理河道)边仅33尖点。
# 主源候选: 汇流肩 — 支流显示足印(K=5放大)触碰主流 → 列级run合并 → 拾取岸跳上支流帽弧=凸包;
#   入口负跳/出口正跳, 与位移直方图(84%平滑0/-1基线+稀疏±脉冲)相容; zoom曲率0.9x均匀相容。
# PART A: 真盘尖点窗四分类 + big/small×elev步进交叉 + run密度 + 粘滞重拾 + x=3725案例 + SOLO世界坐标
# PART B: 合成对照 B1平滑链>0轮廓(期望0) B2陡/缓支流(期望凸包尖点) B3中心线摆动(自折签名)
import numpy as np, struct, os, glob, math

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
SEEDHEX = 'fa21cf3b2db81b9'
N = 2048 * 2048; SENT = -32768
ROWS, COLS = 160, 520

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

def cusps(b):
    d2 = np.abs(np.diff(np.diff(np.asarray(b, float))))
    return np.nonzero(np.isfinite(d2) & (d2 >= 3))[0]

# ---------- PART A ----------
tl = sorted(glob.glob(os.path.join(CACHE, 'v31', 'tile-2048-halo-128', 'seed-' + SEEDHEX, '**', '*.tdh'), recursive=True))
target = next((p for p in tl if os.path.basename(p) == '-1_2.tdh'), tl[0])
tail5, elev, mask, ws = read_any(target)
oi, oj = tail5[0], tail5[1]
stamped = ws != SENT
wsm = np.where(stamped, ws, 0).astype(np.float64) / 8.0
water = stamped & (wsm > elev + 0.5)
core = stamped & (mask >= 140)
cruns = [col_runs(core, j) for j in range(2048)]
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
tw = np.array([p[0] for p in wp], float); bw = np.array([p[1] for p in wp], float)
width = bw - tw + 1
ct, cb = cusps(tw), cusps(bw)
d1t = np.diff(tw); d1b = np.diff(bw)
idsw_set = set(k for k in range(1, n) if min(wp[k-1][1], wp[k][1]) < max(wp[k-1][0], wp[k][0]))
wj_set = set(k for k in range(1, n) if abs(width[k] - width[k-1]) >= 3)
print('[A0] n=%d 顶尖%d 底尖%d | 拾取run断裂列%d | 宽跳(>=3)列%d' % (n, len(ct), len(cb), len(idsw_set), len(wj_set)))

le_t = elev[np.maximum(tw - 1, 0).astype(int), jj].astype(float)
le_b = elev[np.minimum(bw + 1, 2047).astype(int), jj].astype(float)
fe_t = np.abs(np.diff(le_t)); fe_b = np.abs(np.diff(le_b))

def classify(cl, edge):
    res = {'FLICKER': [], 'WIDTH': [], 'NEAR': [], 'SOLO': []}
    for i in cl:
        k0 = max(0, i - 1); k1 = min(n - 1, i + 3)
        ks = range(k0, k1 + 1)
        if any(k in idsw_set for k in ks): c = 'FLICKER'
        elif any(k in wj_set for k in ks): c = 'WIDTH'
        else:
            near = False
            for k in ks:
                j = int(jj[k]); pk = wp[k]
                for r in wruns[j]:
                    if r == pk: continue
                    e = r[0] if edge == 't' else r[1]
                    if abs(e - (pk[0] if edge == 't' else pk[1])) <= 8: near = True
            c = 'NEAR' if near else 'SOLO'
        res[c].append(i)
    return res

def report(res, d1, fe_, tag):
    parts = []
    for c in ('FLICKER', 'WIDTH', 'NEAR', 'SOLO'):
        L = res[c]
        if not L: parts.append('%s 0' % c); continue
        big = sum(1 for i in L if max(abs(d1[min(i+1, len(d1)-1)]), abs(d1[min(i+2, len(d1)-1)])) >= 4)
        es = sum(1 for i in L if max(fe_[i], fe_[min(i+1, len(fe_)-1)]) >= 1)
        parts.append('%s %d(big%d, elev步%d)' % (c, len(L), big, es))
    print('[A1-%s] %s' % (tag, ' | '.join(parts)))

res_t = classify(ct, 't'); res_b = classify(cb, 'b')
report(res_t, d1t, fe_t, '顶岸'); report(res_b, d1b, fe_b, '底岸')
cusp_cols = set()
for i in ct: cusp_cols.update(range(max(0, i), min(n, i + 3)))
nrc = np.array([len(wruns[int(j)]) for j in jj])
print('[A2] 顶尖点列∩宽跳列 %.2f (%d/%d) | 列run密度: 尖点列%.1f vs 全段%.1f' %
      (len(cusp_cols & wj_set) / max(len(cusp_cols), 1), len(cusp_cols & wj_set), len(cusp_cols),
       float(np.mean([nrc[k] for k in sorted(cusp_cols)])), float(nrc.mean())))

midr = int((np.nanmin(tw) + np.nanmax(bw)) // 2)
solo = res_t['SOLO'] + res_b['SOLO']
if solo:
    xs = sorted(set(int(jj[min(i + 2, n - 1)]) for i in solo))[:8]
    print('[A3] SOLO尖点世界坐标: ' + ' '.join('/tp %d ~ %d' % (oj + x, oi + midr) for x in xs))

k141 = int(np.nonzero(jj == 141)[0][0])
print('[A4] x=3725(列141)案例, 列135-149 (*=拾取run, [顶,底]):')
for k in range(max(0, k141 - 6), min(n, k141 + 9)):
    j = int(jj[k])
    print('  col%-4d x=%d %s' % (j, oj + j, ' '.join(('*' if r == wp[k] else ' ') + '[%d,%d]' % r for r in wruns[j])))

def sticky(runs, first):
    out = [first]
    for k in range(1, n):
        prev = out[-1]; j = int(jj[k]); rj = runs[j]
        if not rj: out.append(prev); continue
        cands = [r for r in rj if min(r[1], prev[1]) >= max(r[0], prev[0])]
        if not cands:
            cands = [r for r in rj if min(abs(r[0] - prev[0]), abs(r[1] - prev[1])) <= 6]
        if not cands: cands = rj
        pc = (prev[0] + prev[1]) / 2.0
        out.append(min(cands, key=lambda r: abs((r[0] + r[1]) / 2.0 - pc)))
    return out

sp = sticky(wruns, wp[0])
ts_ = np.array([p[0] for p in sp], float); bs_ = np.array([p[1] for p in sp], float)
print('[A5] 粘滞重拾: 顶%d 底%d (原 %d/%d)' % (len(cusps(ts_)), len(cusps(bs_)), len(ct), len(cb)))

# ---------- PART B ----------
def d8_centerline():
    segs = [(120, 0), (17, 1), (140, 0), (28, 0.5), (195, 0)]
    ys, y = [], 60.0
    for cnt, slope in segs:
        for _ in range(cnt): y += slope; ys.append(y)
    return np.round(np.array(ys))

def hermite_samples(rows, step):
    m = len(rows); pts = []
    for i in range(m - 1):
        p0, p1 = float(rows[i]), float(rows[i + 1])
        t0 = (float(rows[min(i + 1, m - 1)]) - float(rows[max(i - 1, 0)])) * 0.5
        t1 = (float(rows[min(i + 2, m - 1)]) - float(rows[i])) * 0.5
        t = 0.0
        while t < 1.0:
            h00 = 2*t**3 - 3*t**2 + 1; h10 = t**3 - 2*t**2 + t
            h01 = -2*t**3 + 3*t**2;    h11 = t**3 - t**2
            pts.append((i + t, p0*h00 + t0*h10 + p1*h01 + t1*h11))
            t += step
    pts.append((m - 1.0, float(rows[-1])))
    return pts

def stamp_discs(samples, radius_at):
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

def edge_top_of(m2):
    t = np.full(m2.shape[1], np.nan)
    for c in range(m2.shape[1]):
        idx = np.nonzero(m2[:, c])[0]
        if idx.size: t[c] = idx[0]
    return t

def main_run_tops(runs, anchor):
    t = np.full(len(runs), np.nan)
    for j, rl in enumerate(runs):
        cand = [r for r in rl if r[0] <= anchor <= r[1]]
        if cand: t[j] = cand[0][0]
        elif rl: t[j] = min(rl, key=lambda r: min(abs(r[0] - anchor), abs(r[1] - anchor)))[0]
    return t

def line_samples(c0, r0, c1, r1, step=0.2):
    d = math.hypot(c1 - c0, r1 - r0); m = max(1, int(math.ceil(d / step)))
    return [(c0 + (c1 - c0) * k / m, r0 + (r1 - r0) * k / m) for k in range(m + 1)]

rows = d8_centerline()
for step in (1.0, 0.2):
    prof = stamp_discs(hermite_samples(rows, step), lambda c, r: 8.0)
    print('[B1] 平滑链 step=%.1f: >0轮廓(足印边)顶边尖点 %d' % (step, len(cusps(edge_top_of(prof > 1e-6)))))

mainS = line_samples(120, 60, 460, 60)
f8 = lambda c, r: 8.0; f5 = lambda c, r: 5.0
for tag, trib, lo, hi in (('陡(斜率3.1/列)', line_samples(280, 6, 294, 50), 282, 306),
                          ('缓(斜率0.3/列)', line_samples(330, 20, 425, 48), 405, 436)):
    prof = np.maximum(stamp_discs(mainS, f8), stamp_discs(trib, f5))
    runsB = [col_runs(prof > 1e-6, j) for j in range(COLS)]
    tB = main_run_tops(runsB, 60)
    vals = ' '.join('-' if np.isnan(v) else str(int(v)) for v in tB[lo:hi])
    print('[B2-%s] 主run顶边尖点 %d | 边值col%d-%d: %s' % (tag, len(cusps(tB)), lo, hi - 1, vals))

wigS = [(c, 60.0 + 2.0 * math.sin(2 * math.pi * (c - 120) / 12.0)) for c in np.arange(120, 460.2, 0.2)]
prof3 = stamp_discs(wigS, f8)
runs3 = [col_runs(prof3 > 1e-6, j) for j in range(COLS)]
print('[B3] 中心线摆动(a=2, lam=12, R=8): 顶边尖点 %d' % len(cusps(main_run_tops(runs3, 60))))