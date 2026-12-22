# -*- coding: utf-8 -*-
# lab13-verdict.py (2026-12-13): 终审 — 修正归属 + 跳幅谱 + 大LENS贴岸核查
# lab12自曝: LENS gap中位260行=盘上其他河流(非主河岸病灶), 73个BUMP:LENS归属多为假关联;
#   真贴岸对象仅9个(TRIB3+ISLAND2+DIST4). 52个WIDTHSTEP确证纯主带跳变.
# 假说(待裁): 病灶=汇流台阶 — 支流注流列accumulation离散跳 -> W∝A^0.4跳一级 -> xK30 -> 岸跳5-20行,
#   阶梯沿主河传播. 与lab8"汇流肩"归因相同, 机制支路不同(半径台阶 vs 带并入).
# 量: 1)窄窗(gap<=120)归属 2)WIDTHSTEP跳幅谱分桶 3)top6大LENS逐gap+渲染图x=4525现场
import numpy as np, struct, os, glob
from collections import Counter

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

def cusps(b):
    d2 = np.abs(np.diff(np.diff(np.asarray(b, float))))
    return np.nonzero(np.isfinite(d2) & (d2 >= 3))[0]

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
print('[0] n=%d 列[%d,%d] oj=%d 宽中位%d' % (n, jj[0], jj[-1], oj, int(np.median(bw-tw+1))))

# ---------- 1) 窄窗贴岸对象重普查 ----------
NEAR = 120
objs = []; active = []
def near_gap(m, r):
    return (m[0] - r[1] - 1) if r[1] < m[0] else (r[0] - m[1] - 1)
for k in range(n):
    j = int(jj[k]); m = wp[k]
    extras = [r for r in wruns[j] if r != m and -NEAR <= near_gap(m, r)]
    new_active = []; used = [False] * len(active)
    for r in extras:
        best, bov = None, 0
        for t, ob in enumerate(active):
            if used[t]: continue
            lr = ob['runs'][-1]
            ov = min(lr[1], r[1]) - max(lr[0], r[0]) + 1
            if ov > bov: bov, best = ov, (t, ob)
        if best is None:
            ob = dict(cols=[], runs=[], touch=[], gap=[], side=[])
            objs.append(ob); new_active.append(ob)
        else:
            t, ob = best; used[t] = True; new_active.append(ob)
        ob['cols'].append(j); ob['runs'].append(r)
        ob['touch'].append(near_gap(m, r) <= 1)
        ob['gap'].append(max(near_gap(m, r), 0)); ob['side'].append('T' if r[1] < m[0] else 'B')
    active = new_active
def classify(ob):
    L = len(ob['cols']); q = max(1, L // 4)
    head = any(ob['touch'][:q]); tail = any(ob['touch'][-q:])
    if head and tail: return 'ISLAND'
    if tail: return 'TRIB'
    if head: return 'DIST'
    return 'PARALLEL'
sig = []
for ob in objs:
    if len(ob['cols']) < 3: continue
    mh = max(e - s + 1 for (s, e) in ob['runs'])
    if mh < 2: continue
    ctr = np.array([(s + e) / 2.0 for (s, e) in ob['runs']])
    cols = np.array(ob['cols'], float)
    slope = abs(np.polyfit(cols, ctr, 1)[0]) if len(cols) >= 2 else 0.0
    sig.append(dict(ob=ob, cls=classify(ob), life=len(ob['cols']), mh=mh, slope=slope,
                    gap=float(np.median(ob['gap'])), x0=ob['cols'][0], x1=ob['cols'][-1]))
cnt = Counter(s['cls'] for s in sig)
print('[1] 窄窗(<=120行)贴岸对象 %d 个: %s' % (len(sig), dict(cnt)))
for s in sorted(sig, key=lambda s: -s['mh'])[:12]:
    print('   %s x[%d,%d] 高%d 命%d 斜率%.2f gap中位%d' % (s['cls'], oj+s['x0'], oj+s['x1'], s['mh'], s['life'], s['slope'], int(s['gap'])))

# ---------- 2) 尖点窄窗归属 + 跳幅谱 ----------
alive = {}
for s in sig:
    for x in range(s['x0'], s['x1'] + 1): alive[x] = s
attr = Counter(); steps = []
for edge, arr in (('t', tw), ('b', bw)):
    d1 = np.diff(arr)
    for i in cusps(arr):
        c = int(jj[min(i + 1, n - 1)])
        jump = max(abs(d1[min(i+1, n-2)]), abs(d1[min(i+2, n-2)])) if n > 2 else 0
        if c in alive:
            attr['NEARBUMP:' + alive[c]['cls']] += 1
        else:
            attr['WIDTHSTEP'] += 1; steps.append((oj + c, edge, jump))
print('[2] 窄窗归属: %s' % dict(attr))
buckets = Counter()
for (x, e, j) in steps: buckets[min(int(j // 4) * 4, 16) if j < 16 else '16+'] += 1
print('[2b] WIDTHSTEP 跳幅谱(|d1|): ' + ' | '.join('%s-%s行:%d' % (b, b+3 if isinstance(b, int) else '', v) for b, v in sorted(buckets.items(), key=lambda kv: str(kv[0]))))
if steps: print('[2c] top8 台阶: ' + ' '.join('x%d(%s跳%d)' % s for s in sorted(steps, key=lambda s: -s[2])[:8]))

# ---------- 3) 大LENS贴岸核查 ----------
LO, HI = int(tw.min()) - 60, int(bw.max()) + 60
big = []
for k in range(n):
    j = int(jj[k]); m = wp[k]
    for r in wruns[j]:
        if r == m: continue
        h = r[1] - r[0] + 1
        if h >= 60 and r[0] < HI and r[1] > LO:
            big.append((j, oj + j, h, near_gap(m, r), r))
seen = set(); uniq = []
for (j, x, h, g, r) in big:
    key = (x // 32, r[0] // 24)
    if key in seen: continue
    seen.add(key); uniq.append((j, x, h, g, r))
print('[3] 大带(h>=60)贴主带样本 %d 处(去重):' % len(uniq))
for (j, x, h, g, r) in uniq[:12]:
    print('   x=%d 高%d 距主带%d行 run[%d,%d]' % (x, h, g, r[0], r[1]))

# ---------- 4) 渲染器 + x=4525 宽窗现场 ----------
def render(j0, j1, r0, r1, tag):
    j0 = max(0, j0); j1 = min(2047, j1); r0 = max(0, r0); r1 = min(2047, r1)
    print('--- %s 世界x[%d,%d] 行[%d,%d] (#=水 ~=足印 .=旱) ---' % (tag, oj + j0, oj + j1, r0, r1))
    print('     ' + ''.join('|' if (j0 + u) % 10 == 0 else ' ' for u in range(j1 - j0 + 1)))
    for r in range(r0, r1 + 1):
        print('%4d %s' % (r, ''.join('#' if water[r, c] else ('~' if stamped[r, c] else '.') for c in range(j0, j1 + 1))))

col = 4525 - oj
hit = np.nonzero(jj == col)[0]
if hit.size:
    k = int(hit[0])
    r0 = max(0, int(tw[k]) - 78); r1 = min(2047, int(bw[k]) + 78)
    if r1 - r0 > 60: r1 = r0 + 60
    render(col - 40, col + 40, r0, r1, 'x=4525 宽窗')
else:
    print('[4] x=4525 不在段内')