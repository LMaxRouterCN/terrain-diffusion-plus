# -*- coding: utf-8 -*-
# lab22-tp.py (2026-12-14): v31/v32 双版站点检测 + C2靶区/tp坐标表 + C2实际作用量判决
# 逻辑同 lab15(-1_2 主河迹, corem=mask>=140, 多起点追迹, 大跳站点|d1|>=9, FUSED/SEP/NONE配对)
# 差异: 参数化两版盘; 站点行->世界z(oi+row) 输出 /tp 坐标; 两版跳幅对比=C2实际作用量。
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

def analyze(algo):
    files = [p for p in glob.glob(os.path.join(CACHE, '**', '*.tdh'), recursive=True) if (os.sep + algo + os.sep) in p]
    target = next((p for p in files if os.path.basename(p) == '-1_2.tdh'), files[0])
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
    # 贴岸带对象(同lab14/15)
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
        sig.append(dict(side=ob['side'], mh=mh, life=L, x0=ob['items'][0][1], x1=ob['items'][-1][1]))
    # 大跳站点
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
                row = int(arr[best + 1]) if np.isfinite(arr[best + 1]) else -1
                raw.append(dict(c=int(jj[best + 1]), edge=edge, jump=int(abs(d1[best])), k=best, row=row))
                k = k2
            else:
                k += 1
    raw.sort(key=lambda s: -s['jump'])
    paired = []
    for p in raw:
        c = p['c']; edge = p['edge']
        fused = [s for s in sig if s['side'] == edge and s['x1'] < c and c - s['x1'] <= 8]
        sep = [s for s in sig if s['side'] == edge and s['x0'] <= c <= s['x1']]
        if fused: cls, ob = 'FUSED', max(fused, key=lambda s: s['mh'])
        elif sep: cls, ob = 'SEP', max(sep, key=lambda s: s['mh'])
        else: cls, ob = 'NONE', None
        p2 = dict(p); p2['cls'] = cls
        paired.append(p2)
    return dict(oj=oj, oi=oi, paired=paired, n=n)

r31 = analyze('v31'); r32 = analyze('v32')
print('[0] v31: 迹长%d 站点%d | v32: 迹长%d 站点%d | oj: %d/%d oi: %d/%d' % (
    r31['n'], len(r31['paired']), r32['n'], len(r32['paired']), r31['oj'], r32['oj'], r31['oi'], r32['oi']))
if r31['oj'] != r32['oj'] or r31['oi'] != r32['oi']:
    print('!! 两版盘头不一致, 对齐不可靠')
m31 = {}; m32 = {}
for p in r31['paired']: m31[(p['c'], p['edge'])] = p
for p in r32['paired']: m32[(p['c'], p['edge'])] = p
keys = sorted(set(m31) | set(m32), key=lambda t: -max((m31[t]['jump'] if t in m31 else 0), (m32[t]['jump'] if t in m32 else 0)))
print('=== 站点对照 + /tp 坐标 (y 自定, FUSED=C2靶区) ===')
for (c, edge) in keys:
    p1 = m31.get((c, edge)); p2 = m32.get((c, edge))
    j1 = p1['jump'] if p1 else 0; j2 = p2['jump'] if p2 else 0
    cls = (p2 or p1)['cls']
    row = (p2 or p1)['row']
    z = r31['oi'] + row if row >= 0 else r31['oi']
    x = r31['oj'] + c
    d = (j2 - j1)
    tag = 'C2靶' if cls == 'FUSED' else '   '
    print('%s x=%d z=%d  %s  跳v31=%-3d 跳v32=%-3d 变化%+d' % (tag, x, z, cls, j1, j2, d))
f31 = sum(1 for p in r31['paired'] if p['cls'] == 'FUSED'); f32 = sum(1 for p in r32['paired'] if p['cls'] == 'FUSED')
fu1 = [m31[k]['jump'] for k in m31 if m31[k]['cls'] == 'FUSED']
fu2 = [m32[k]['jump'] for k in m32 if m32[k]['cls'] == 'FUSED']
only31 = [k for k in sorted(set(m31) - set(m32))]
only32 = [k for k in sorted(set(m32) - set(m31))]
print('[E] 仅v31站点(C2消灭候选): %s' % ' '.join('x%d%s' % (r31['oj']+c0, e0) for (c0, e0) in only31))
print('[E] 仅v32站点(C2新增候选): %s' % ' '.join('x%d%s' % (r32['oj']+c0, e0) for (c0, e0) in only32))
if fu1 and fu2:
    print('[F] FUSED: v31中位跳%.0f v32中位跳%.0f (C2设计预期: 显著下降)' % (np.median(fu1), np.median(fu2)))