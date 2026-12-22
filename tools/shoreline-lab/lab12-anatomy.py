# -*- coding: utf-8 -*-
# lab12-anatomy.py (2026-12-13): 病灶二维真面目 — 鼓包普查 + 尖点归属 + ASCII渲染
# 候选: a)小支流肥瓣(TRIB: 额外run对角入汇尾部并入主带) b)平行辫状(LENS: 全程分离, 中心斜率~0沿带向)
#       c)主带自身宽度台阶(病灶列无额外run, 纯主带宽跳 — 汇流列accumulation离散跳x30放大)
#       附带 ISLAND(两端贴主带=江心洲) DIST(头贴尾离=分汊)
# 渲染: '#'=水 '~'=足印非水 '.'=旱; x=3725 + 6 SOLO + 普查top2鼓包 + 干净对照段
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
print('[0] 段n=%d 列[%d,%d] oj=%d 主带宽中位%d 顶岸[%d,%d]' % (n, jj[0], jj[-1], oj, int(np.median(bw-tw+1)), int(tw.min()), int(bw.max())))

# ---------- 鼓包普查 ----------
LO, HI = max(0, int(tw.min()) - 60), min(2047, int(bw.max()) + 60)
objs = []; active = []
for k in range(n):
    j = int(jj[k]); m = wp[k]
    extras = [r for r in wruns[j] if r != m and r[0] < HI and r[1] > LO]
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
        gap = (m[0] - r[1] - 1) if r[1] < m[0] else (r[0] - m[1] - 1)
        ob['cols'].append(j); ob['runs'].append(r)
        ob['touch'].append(gap <= 1)
        ob['gap'].append(max(gap, 0)); ob['side'].append('T' if r[1] < m[0] else 'B')
    active = new_active

def classify(ob):
    L = len(ob['cols']); q = max(1, L // 4)
    head = any(ob['touch'][:q]); tail = any(ob['touch'][-q:])
    if head and tail: return 'ISLAND'
    if tail: return 'TRIB'
    if head: return 'DIST'
    return 'LENS'

sig = []
for ob in objs:
    if len(ob['cols']) < 3: continue
    mh = max(e - s + 1 for (s, e) in ob['runs'])
    if mh < 2: continue
    ctr = np.array([(s + e) / 2.0 for (s, e) in ob['runs']])
    cols = np.array(ob['cols'], float)
    slope = abs(np.polyfit(cols, ctr, 1)[0]) if len(cols) >= 2 else 0.0
    sig.append(dict(ob=ob, cls=classify(ob), life=len(ob['cols']), mh=mh,
                    slope=slope, gap=float(np.median(ob['gap'])),
                    x0=ob['cols'][0], x1=ob['cols'][-1]))
from collections import Counter
cnt = Counter(s['cls'] for s in sig)
print('[1] 鼓包对象 %d 个 (寿命>=3列且高>=2行); 分类: %s' % (len(sig), dict(cnt)))
for cl in ('TRIB', 'LENS', 'ISLAND', 'DIST'):
    sub = [s for s in sig if s['cls'] == cl]
    if not sub: continue
    print('   [%s] n=%d 寿命中位%d 高中位%d |中心斜率|中位%.2f 离岸gap中位%d' % (
        cl, len(sub), int(np.median([s['life'] for s in sub])), int(np.median([s['mh'] for s in sub])),
        float(np.median([s['slope'] for s in sub])), int(np.median([s['gap'] for s in sub]))))
print('[1b] top6 鼓包(按高): ' + ' | '.join('%s x[%d,%d] 高%d 命%d 斜率%.2f' % (s['cls'], oj+s['x0'], oj+s['x1'], s['mh'], s['life'], s['slope']) for s in sorted(sig, key=lambda s: -s['mh'])[:6]))
print('[1c] 多run列 %d/%d (%.1f%%)' % (sum(1 for k in range(n) if len([r for r in wruns[int(jj[k])] if r != wp[k] and r[0] < HI and r[1] > LO]) > 0), n, 100.0*sum(1 for k in range(n) if len([r for r in wruns[int(jj[k])] if r != wp[k] and r[0] < HI and r[1] > LO]) > 0)/n))

# ---------- 尖点归属 ----------
alive = {}
for s in sig:
    for x in range(s['x0'], s['x1'] + 1): alive[x] = s
attr = Counter(); wsolo = []
for edge, arr in (('t', tw), ('b', bw)):
    for i in cusps(arr):
        c = int(jj[min(i + 1, n - 1)])
        attr['BUMP:' + alive[c]['cls'] if c in alive else 'WIDTHSTEP'] += 1
        if c not in alive: wsolo.append((oj + c, edge, int(arr[i+1]) if i + 1 < n else -1))
print('[2] 尖点归属: %s' % dict(attr))
if wsolo: print('[2b] WIDTHSTEP 尖点(主带自台阶, 无鼓包) top10: ' + ' '.join('x%d(%s岸跳到%d)' % (x, e, v) for (x, e, v) in sorted(wsolo)[:10]))

# ---------- 渲染 ----------
def render(j0, j1, r0, r1, tag):
    j0 = max(0, j0); j1 = min(2047, j1); r0 = max(0, r0); r1 = min(2047, r1)
    if r1 - r0 > 43:
        mid = (r0 + r1) // 2; r0, r1 = mid - 21, mid + 21
    print('--- %s 世界x[%d,%d] 行[%d,%d] (|=10列, #=水 ~=足印非水 .=旱) ---' % (tag, oj + j0, oj + j1, r0, r1))
    print('     ' + ''.join('|' if (j0 + u) % 10 == 0 else ' ' for u in range(j1 - j0 + 1)))
    for r in range(r0, r1 + 1):
        line = []
        for c in range(j0, j1 + 1):
            line.append('#' if water[r, c] else ('~' if stamped[r, c] else '.'))
        print('%4d %s' % (r, ''.join(line)))

def lesion_view(xworld, tag):
    col = xworld - oj
    hit = np.nonzero(jj == col)[0]
    if hit.size == 0:
        print('[%s] x=%d (列%d) 不在主段, 跳过' % (tag, xworld, col)); return
    k = int(hit[0])
    bumps = [s for s in sig if s['x0'] <= col <= s['x1']]
    if bumps:
        s = max(bumps, key=lambda s: s['mh'])
        rs = [rr for (rr, c) in zip(s['ob']['runs'], s['ob']['cols']) if abs(c - col) <= 30]
        r0 = min(min(rr[0] for rr in rs), int(tw[k])) - 2
        r1 = max(max(rr[1] for rr in rs), int(bw[k])) + 2
        info = '鼓包%s 高%d' % (s['cls'], s['mh'])
    else:
        r0, r1 = int(tw[k]) - 24, int(bw[k]) + 6
        info = '无鼓包(纯主带)'
    render(col - 32, col + 32, r0, r1, '%s x=%d %s' % (tag, xworld, info))

for x in (3725, 4465, 4525, 4564, 4969, 5470, 5482):
    lesion_view(x, '病灶')
for s in sorted(sig, key=lambda s: -s['mh'])[:2]:
    pk = s['ob']['cols'][0] + int(np.argmax([e - rs + 1 for (rs, e) in s['ob']['runs']]))
    kk = int(np.nonzero(jj == pk)[0][0]) if np.any(jj == pk) else 0
    render(pk - 32, pk + 32, min(s['ob']['runs'][0][0], int(tw[kk])) - 2,
           max(s['mh'] + s['ob']['runs'][0][0], int(tw[kk])) + 6,
           '大鼓包 %s x=%d 高%d' % (s['cls'], oj + pk, s['mh']))
dirty = set()
for arr in (tw, bw):
    for i in cusps(arr):
        for d in (0, 1, 2): dirty.add(int(jj[min(i + d, n - 1)]))
for s in sig: dirty.update(range(s['x0'], s['x1'] + 1))
best = (0, None); run0 = None
for k in range(n):
    c = int(jj[k])
    if c not in dirty:
        if run0 is None: run0 = c
        if c - run0 > best[0]: best = (c - run0, run0)
    else: run0 = None
if best[1] is not None:
    cc = best[1] + best[0] // 2
    kk = int(np.nonzero(jj == cc)[0][0])
    render(cc - 20, cc + 20, int(tw[kk]) - 12, int(bw[kk]) + 8, '干净对照段 x=%d' % (oj + cc))