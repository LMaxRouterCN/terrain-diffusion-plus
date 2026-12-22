# -*- coding: utf-8 -*-
# lab15-tapercheck.py (2026-12-13): A方案(汇口显示半径过渡)终审 — 去重+站点结构+投影
# 事故: 上轮code标签损坏, exec空跑, 本文件从未落盘, 本轮净化重发.
# 设计修正: 原重模拟有原理性缺陷 — 融合列之后支流带已并入主run, 列空间无法分离
#   带的贡献, 重画必然按构造得出 f_min*跳变, 无独立信息. 改为纯真数据测量:
#   [1] 大跳站点d1直取(一步=两个d2尖点, lab14的25+25事件是双计, 唯一站点~12-15)
#   [2] 贴岸带对象(同lab14)  [3] 站点-带配对FUSED/SEP/NONE  [4] FUSED相关+投影
#   [5] 融合后回岸列数  [6] top8站点run结构钉死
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
print('[0] n=%d oj=%d 宽中位%d' % (n, oj, int(np.median(bw - tw + 1))))

# ---------- [1] 大跳站点(d1直取, 连续段合并取max=天然去双计) ----------
raw = []
for edge, arr in (('T', tw), ('B', bw)):
    d1 = np.diff(arr)
    k = 1
    while k < n - 1:
        if abs(d1[k]) >= 9:
            best = k; k2 = k
            while k2 < n - 1 and abs(d1[k2]) >= 9:
                if abs(d1[k2]) > abs(d1[best]): best = k2
                k2 += 1
            raw.append((int(jj[best + 1]), edge, int(abs(d1[best])), best))
            k = k2
        else:
            k += 1
raw.sort(key=lambda s: -s[2])
print('[1] 大跳站点(|d1|>=9) %d 个: %s' % (len(raw), ' '.join('x%d(%s%d)' % (oj + s[0], s[1], s[2]) for s in raw)))

# ---------- [2] 贴岸带对象(同lab14: 同侧gap<=20, 高>=5, 命>=3) ----------
objs = []; active = []
for k in range(n):
    j = int(jj[k]); m = wp[k]
    extras = []
    for r in wruns[j]:
        if r == m: continue
        gt = m[0] - r[1] - 1 if r[1] < m[0] else -1
        gb = r[0] - m[1] - 1 if r[0] > m[1] else -1
        side = 'T' if 0 <= gt <= 20 else ('B' if 0 <= gb <= 20 else None)
        if side is None: continue
        extras.append((r, side, gt if side == 'T' else gb))
    new_active = []; used = [False] * len(active)
    for (r, side, gp) in extras:
        best, bov = None, 0
        for t, ob in enumerate(active):
            if used[t] or ob['side'] != side: continue
            lr = ob['items'][-1][0]
            ov = min(lr[1], r[1]) - max(lr[0], r[0]) + 1
            if ov > bov: bov, best = ov, (t, ob)
        if best is None:
            ob = dict(side=side, items=[]); objs.append(ob); new_active.append(ob)
        else:
            t, ob = best; used[t] = True; new_active.append(ob)
        ob['items'].append((r, j, gp))
    active = new_active
sig = []
for ob in objs:
    L = len(ob['items'])
    if L < 3: continue
    mh = max(r[1] - r[0] + 1 for (r, j, gp) in ob['items'])
    if mh < 5: continue
    sig.append(dict(side=ob['side'], items=ob['items'], mh=mh, life=L,
                    x0=ob['items'][0][1], x1=ob['items'][-1][1]))
print('[2] 贴岸带对象 %d 个(高>=5命>=3)' % len(sig))

# ---------- [3] 站点-带配对 ----------
paired = []
for (c, edge, jump, k0) in raw:
    fused = [s for s in sig if s['side'] == edge and s['x1'] < c and c - s['x1'] <= 8]
    sep = [s for s in sig if s['side'] == edge and s['x0'] <= c <= s['x1']]
    if fused:
        cls, ob = 'FUSED', max(fused, key=lambda s: s['mh'])
    elif sep:
        cls, ob = 'SEP', max(sep, key=lambda s: s['mh'])
    else:
        cls, ob = 'NONE', None
    paired.append(dict(c=c, edge=edge, jump=jump, k=k0, cls=cls, ob=ob))
cnt = {}
for p in paired: cnt[p['cls']] = cnt.get(p['cls'], 0) + 1
print('[3] 配对: %s' % cnt)
for p in paired:
    if p['cls'] == 'NONE':
        print('   x%d %s 跳%d NONE' % (oj + p['c'], p['edge'], p['jump']))
    else:
        print('   x%d %s 跳%d %s 带高%d 命%d x[%d,%d]' % (
            oj + p['c'], p['edge'], p['jump'], p['cls'], p['ob']['mh'], p['ob']['life'],
            oj + p['ob']['x0'], oj + p['ob']['x1']))

# ---------- [4] FUSED相关 + f_min投影 ----------
fu = [p for p in paired if p['cls'] == 'FUSED']
if fu:
    ratios = [p['jump'] / float(p['ob']['mh']) for p in fu]
    print('[4] FUSED n=%d jump/带高 中位%.2f (理论~1.0: 跳幅=带高)' % (
        len(fu), float(np.median(ratios))))
for f in (0.2, 0.35, 0.5):
    proj = [(p['jump'] * f, p['c']) for p in paired]
    below9 = sum(1 for (v, c) in proj if v < 9)
    below5 = sum(1 for (v, c) in proj if v < 5)
    (vmax, cmax) = max(proj)
    print('[4b] f_min=%.2f 投影(上限估计): <9行 %d/%d | <5行 %d/%d | 残留最大 %.0f@x%d' % (
        f, below9, len(proj), below5, len(proj), vmax, oj + cmax))

# ---------- [5] 融合后回岸列数 ----------
climb = []
for p in fu:
    arr = tw if p['edge'] == 'T' else bw
    kk = p['k'] + 1
    base = float(np.nanmedian(arr[max(0, kk - 13):kk]))
    cnt2 = 0
    while kk + cnt2 < n:
        v = arr[kk + cnt2]
        if p['edge'] == 'T' and v >= base - 3: break
        if p['edge'] == 'B' and v <= base + 3: break
        cnt2 += 1
    climb.append(cnt2)
if climb:
    print('[5] 融合后回岸列数: %s 中位%d (楔形化后坡度随f_min再缩)' % (
        climb, int(np.median(climb))))

# ---------- [6] top8站点run结构钉死 ----------
for p in paired[:8]:
    c = p['c']
    print('[6] x%d %s 跳%d %s:' % (oj + c, p['edge'], p['jump'], p['cls']))
    for cc in range(max(0, c - 2), min(2047, c + 2)):
        rs = ' '.join('[%d,%d]h%d' % (r[0], r[1], r[1] - r[0] + 1) for r in wruns[cc])
        print('   col%d(x%d)%s: %s' % (cc, oj + cc, '*' if cc == c else ' ', rs))