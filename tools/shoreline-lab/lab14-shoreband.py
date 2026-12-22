# -*- coding: utf-8 -*-
# lab14-shoreband.py (2026-12-13): 终审二 — 分岸配对 + 贴岸带身份 + 融合机制钉死
# lab13b教训: ①gap不分岸(t岸尖点配底岸带=错配) ②尖点列≠跳变列(x3724标记/x3725跳) ③core平滑61台阶vs water158, 交集5
#   = 半径平滑, 台阶来自水面线; ④大跳多数与gap1-6贴岸带同列, 跳幅≈带高; 带高36-52≈近级支流显示带(宽比0.53-0.76x68)
# 新假说: 扇瓣=近级支流锐角汇入的平行贴岸段(带本体是岸上鼓包, 两端融合点突变), lab10修的"汇口圆头"是错误对象
# 量: 1)跳变列分岸事件表+四类交叉(同侧带/无带 x 跳幅) 2)贴岸带对象普查(高/长/侧/间距/mask物理身份)
#     3)大跳(>=9)列±3列run清单 4)渲染x5029-5046聚簇+x3725融合区 5)小跳间距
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
tw = np.array([p[0] for p in wp], float); bw = np.array([p[1] for p in wp], float)
print('[0] n=%d oj=%d 宽中位%d' % (n, oj, int(np.median(bw-tw+1))))

# ---------- 1) 跳变列分岸事件表 ----------
events = []  # (x, edge, jump, cls, bandH, gap)
for edge, arr in (('t', tw), ('b', bw)):
    d1 = np.diff(arr)
    for i in cusps(arr):
        k = i if abs(d1[i]) >= abs(d1[min(i+1, n-2)]) else min(i+1, n-2)
        jump = abs(d1[k])
        jc = int(jj[min(k+1, n-1)])  # 跳变后列
        hit = np.nonzero(jj == jc)[0]
        if not hit.size: continue
        kk = int(hit[0]); m = wp[kk]
        if edge == 't':
            cands = [r for r in wruns[jc] if r[1] < m[0] and m[0]-r[1]-1 <= 20]
            gp = (m[0]-r[1]-1) if (r := max(cands, key=lambda r: r[1]-r[0], default=None)) else 9999
        else:
            cands = [r for r in wruns[jc] if r[0] > m[1] and r[0]-m[1]-1 <= 20]
            gp = (r[0]-m[1]-1) if (r := max(cands, key=lambda r: r[1]-r[0], default=None)) else 9999
        cls = 'SAME-SIDE' if gp <= 20 else 'NOBAND'
        events.append((oj+jc, edge, jump, cls, (r[1]-r[0]+1) if r else -1, gp))
ct = Counter()
for (x, e, j, c, h, g) in events:
    ct[(c, '2-4' if j < 5 else '5-8' if j < 9 else '9+')] += 1
print('[1] 事件%d个 四类交叉:' % len(events))
for c in ('SAME-SIDE', 'NOBAND'):
    print('   %-10s: 2-4行%d | 5-8行%d | 9+行%d' % (c, ct[(c,'2-4')], ct[(c,'5-8')], ct[(c,'9+')]))
ss = sorted([e for e in events if e[3] == 'SAME-SIDE' and e[2] >= 9], key=lambda e: -e[2])
print('[1b] 同侧带大跳明细: ' + ' '.join('x%d(%s跳%.0f带高%dgap%d)' % (e[0], e[1], e[2], e[4], e[5]) for e in ss[:12]))
nb = sorted([e for e in events if e[3] == 'NOBAND' and e[2] >= 9], key=lambda e: -e[2])
print('[1c] 无带大跳明细: ' + (' '.join('x%d(%s跳%.0f)' % (e[0], e[1], e[2]) for e in nb[:12]) if nb else '无'))

# ---------- 2) 贴岸带对象普查(同侧gap<=20) ----------
objs = []; active = []
for k in range(n):
    j = int(jj[k]); m = wp[k]
    extras = []
    for r in wruns[j]:
        if r == m: continue
        gt = m[0]-r[1]-1 if r[1] < m[0] else -1
        gb = r[0]-m[1]-1 if r[0] > m[1] else -1
        side = 'T' if 0 <= gt <= 20 else ('B' if 0 <= gb <= 20 else None)
        if side: extras.append((r, side))
    new_active = []; used = [False]*len(active)
    for (r, side) in extras:
        best, bov = None, 0
        for t, ob in enumerate(active):
            if used[t] or ob['side'] != side: continue
            lr = ob['runs'][-1]
            ov = min(lr[1], r[1]) - max(lr[0], r[0]) + 1
            if ov > bov: bov, best = ov, (t, ob)
        if best is None:
            ob = dict(cols=[], runs=[], side=side); objs.append(ob); new_active.append(ob)
        else:
            t, ob = best; used[t] = True; new_active.append(ob)
        ob['cols'].append(j); ob['runs'].append(r)
    active = new_active
sig = []
for ob in objs:
    if len(ob['cols']) < 3: continue
    mh = max(e-s+1 for (s, e) in ob['runs'])
    if mh < 5: continue
    hi = int(np.argmax([e - s + 1 for (s, e) in ob['runs']]))  # lab14fix: 括号笔误修正, pk/rc取最高run
    pk = ob['cols'][hi]
    rc = ob['runs'][hi]
    mk = int(mask[(rc[0]+rc[1])//2, pk])  # 带中心mask值(物理身份)
    sig.append(dict(x0=ob['cols'][0], x1=ob['cols'][-1], mh=mh, life=len(ob['cols']),
                    side=ob['side'], mask=mk, ob=ob))
print('[2] 贴岸带对象(同侧gap<=20, 高>=5, 命>=3列): %d个 | 侧: T%d/B%d | 高中位%d | 命中位%d | mask中心中位%d' % (
    len(sig), sum(1 for s in sig if s['side']=='T'), sum(1 for s in sig if s['side']=='B'),
    int(np.median([s['mh'] for s in sig])), int(np.median([s['life'] for s in sig])),
    int(np.median([s['mask'] for s in sig]))))
xs = sorted(s['x0'] for s in sig)
if len(xs) > 2:
    gaps = [xs[q+1]-xs[q] for q in range(len(xs)-1)]
    print('[2b] 对象起点间距: 中位%d | 桶 1-10:%d 11-30:%d 31-80:%d 81+:%d' % (
        int(np.median(gaps)), sum(1 for g in gaps if g<=10), sum(1 for g in gaps if 11<=g<=30),
        sum(1 for g in gaps if 31<=g<=80), sum(1 for g in gaps if g>80)))
for s in sorted(sig, key=lambda s: -s['mh'])[:10]:
    print('   x[%d,%d] 高%d 命%d 侧%s mask%d' % (oj+s['x0'], oj+s['x1'], s['mh'], s['life'], s['side'], s['mask']))

# ---------- 3) 大跳(>=9)列±3列run清单 ----------
def dump_runs(xw, tag):
    c = xw - oj
    hit = np.nonzero(jj == c)[0]
    if not hit.size: print('[%s] x=%d 不在段' % (tag, xw)); return
    k = int(hit[0])
    print('[%s] x=%d (列%d, 主带run%s):' % (tag, xw, c, wp[k]))
    for cc in range(max(0, c-3), min(2047, c+4)):
        rs = ' '.join('[%d,%d]h%d' % (r[0], r[1], r[1]-r[0]+1) for r in wruns[cc])
        star = '*' if cc == c else ' '
        print('   col%d%s x%d: %s' % (cc, star, oj+cc, rs))

for (x, e, j, c, h, g) in ss[:3]: dump_runs(x, '同侧大跳')
for (x, e, j, c, h, g) in nb[:2]: dump_runs(x, '无带大跳')

# ---------- 4) 渲染 ----------
def render(j0, j1, r0, r1, tag):
    j0 = max(0, j0); j1 = min(2047, j1); r0 = max(0, r0); r1 = min(2047, r1)
    print('--- %s x[%d,%d] 行[%d,%d] (#=水 ~=足印 .=旱) ---' % (tag, oj+j0, oj+j1, r0, r1))
    for r in range(r0, r1 + 1):
        print('%4d %s' % (r, ''.join('#' if water[r, c] else ('~' if stamped[r, c] else '.') for c in range(j0, j1 + 1))))

# x5046 聚簇窗: t岸与上方带
c = 5046 - oj
hit = np.nonzero(jj == c)[0]
if hit.size:
    k = int(hit[0])
    render(c-24, c+24, int(tw[k]) - 58, int(tw[k]) + 6, 'x5046聚簇(顶岸+带)')
# x4470
c = 4470 - oj
hit = np.nonzero(jj == c)[0]
if hit.size:
    k = int(hit[0])
    render(c-24, c+24, int(tw[k]) - 58, int(tw[k]) + 6, 'x4470(顶岸+带)')
# x3725 融合区: 大带底890-主带顶898
render(3725-oj-30, 3725-oj+30, 858, 910, 'x3725融合区(大带底~主带顶)')

# ---------- 5) 小跳间距 ----------
small = sorted(set(e[0] for e in events if e[2] < 5))
if len(small) > 2:
    gp = [small[q+1]-small[q] for q in range(len(small)-1)]
    print('[5] 小跳(<5行)%d个 起点间距: 中位%d | 桶 1-5:%d 6-15:%d 16-40:%d 41+:%d' % (
        len(small), int(np.median(gp)), sum(1 for g in gp if g<=5), sum(1 for g in gp if 6<=g<=15),
        sum(1 for g in gp if 16<=g<=40), sum(1 for g in gp if g>40)))
