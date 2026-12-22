# -*- coding: utf-8 -*-
# lab13b-final.py (2026-12-13): 终审 — 分层裁决 + 台阶层次定位 + x=3725结构
# lab13教训: 窗口条件-NEAR<=gap方向反了, [1][2]作废. [3]有效: 全盘贴岸(<=50行)大带仅x=3725(距7行高108).
# 假说: 137尖点=大跳(贴岸带并入, lab8"汇流肩"对此成立) + 中小跳(主带半径台阶xK30, lab8 WIDTH 97%对此成立).
# 量: 1)每尖点列最近额外run gap(逐列直量) 2)跳幅|d1|按贴岸(gap<=20)/远(>20)分组谱 3)病灶列core(物理)vs water(显示)宽度并排
#     4)x=3725列run结构 5)core尖点数复计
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

def run_gap(m, r):
    # r在m上方: m[0]-r[1]-1; 下方: r[0]-m[1]-1; 重叠: 负
    if r[1] < m[0]: return m[0] - r[1] - 1
    if r[0] > m[1]: return r[0] - m[1] - 1
    return -1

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
print('[0] n=%d oj=%d 宽中位%d' % (n, oj, int(np.median(bw-tw+1))))

# ---------- 1) 每尖点列最近额外run gap + 分组跳幅谱 ----------
rows_out = []
for edge, arr in (('t', tw), ('b', bw)):
    d1 = np.diff(arr)
    for i in cusps(arr):
        c = int(jj[min(i + 1, n - 1)])
        k = int(np.nonzero(jj == c)[0][0]) if np.any(jj == c) else None
        if k is None: continue
        m = wp[k]
        g = min((run_gap(m, r) for r in wruns[c] if r != m), default=9999)
        jump = max(abs(d1[min(i+1, n-2)]), abs(d1[min(i+2, n-2)]))
        rows_out.append((oj + c, edge, jump, g))
near = [r for r in rows_out if r[3] <= 20]
far  = [r for r in rows_out if r[3] > 20]
print('[1] 尖点 %d: 贴岸(gap<=20) %d | 远(>20) %d | 重叠(gap=-1) %d' % (
    len(rows_out), len(near), len(far), sum(1 for r in rows_out if r[3] == -1)))
def bucket(rs):
    c = Counter()
    for (x, e, j, g) in rs:
        c['2-4' if j < 5 else '5-8' if j < 9 else '9-20' if j < 21 else '21-60' if j < 61 else '60+'] += 1
    return dict(c)
print('[1b] 贴岸组跳幅谱: %s' % bucket(near))
print('[1c] 远组跳幅谱:   %s' % bucket(far))
print('[1d] 贴岸组明细: ' + ' '.join('x%d(%s跳%d,gap%d)' % r for r in sorted(near, key=lambda r: -r[2])[:15]))
print('[1e] 远组大跳(>20)明细: ' + ' '.join('x%d(%s跳%d)' % (r[0], r[1], r[2]) for r in sorted(far, key=lambda r: -r[2])[:12] if r[2] > 20))

# ---------- 2) 台阶层次: core宽 vs water宽 并排 ----------
cp = pick(cruns, trace)
cp2 = [cp[k] for k in range(i0, i1)]
has_core = np.array([p is not None for p in cp2])
cw = np.array([p[1]-p[0]+1 if p else np.nan for p in cp2], float)
ww = bw - tw + 1
print('[2] core覆盖 %d/%d | core宽中位%d water宽中位%d' % (int(has_core.sum()), n, int(np.nanmedian(cw)), int(np.median(ww))))
def cnt_cusps(a):
    a2 = a[np.isfinite(a)]
    if a2.size < 3: return 0
    return int((np.abs(np.diff(np.diff(a2))) >= 3).sum())
print('[2b] 尖点数: water宽 %d | core宽 %d (物理层台阶数)' % (cnt_cusps(ww), cnt_cusps(cw)))
# 病灶列并排
for xw in (3911, 4248, 4292, 4385, 4395):
    c = xw - oj
    hit = np.nonzero(jj == c)[0]
    if not hit.size: continue
    k0 = int(hit[0])
    print('[病灶 x=%d] col  water宽 | core宽' % xw)
    for k in range(max(0, k0-4), min(n, k0+5)):
        print('   x%d  %4d | %s' % (oj+jj[k], int(ww[k]), ('%4d' % int(cw[k])) if np.isfinite(cw[k]) else '  --'))

# ---------- 3) x=3725 列 run 结构 ----------
c = 3725 - oj
print('[3] x=3725 (列%d) 全部水runs:' % c)
for r in wruns[c]:
    print('   run[%d,%d] 高%d' % (r[0], r[1], r[1]-r[0]+1))
for k in range(n):
    if jj[k] == c:
        print('   主带拾取 run=%s | 全列gap: %s' % (wp[k], sorted(set(run_gap(wp[k], r) for r in wruns[c] if r != wp[k]))))

# ---------- 4) core尖点位置 vs water尖点位置 ----------
ccw = cusps(cw); cww = cusps(ww)
px = set(int(jj[min(i+1, n-1)]) for i in cww)
pc = set(int(jj[min(i+1, n-1)]) for i in ccw if np.isfinite(cw[min(i+2, n-1)]))
print('[4] water尖点%d列 core尖点%d列 交集%d (core台阶只解释%.0f%%)' % (len(px), len(pc), len(px & pc), 100.0*len(px & pc)/max(len(px),1)))