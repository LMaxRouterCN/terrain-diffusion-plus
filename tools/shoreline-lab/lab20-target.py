# -*- coding: utf-8 -*-
# lab20-target.py (2026-12-14): max 两截图坐标在 v32 盘面上的病灶复现
# 换算规则(zoom-lab.py L131/L137 钉死): 盘头 tail5[0]=oi(z原点), tail5[1]=oj(x原点);
#   row = world_z - oi, col = world_x - oj。自动扫描 v32 全部 tdh 找包含该坐标的盘。
# 渲染: '#'=water / 'o'=dry且film>1.5m(厚膜旱格) / '.'=其他。统计: 窗内水带run数/列向缝数/film分布。
import numpy as np, struct, os, glob

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
N = 2048 * 2048; SENT = -32768
TARGETS = [(4142, -1764, 'A-大水体边'), (4897, -4291, 'B-蜿蜒河')]

def read_any(path):
    hlen = os.path.getsize(path) - 8 * N
    with open(path, 'rb') as f:
        h = f.read(hlen)
        f.seek(hlen);       elev = np.fromfile(f, '>i2', N).reshape(2048, 2048)
        f.seek(hlen + 4*N); mask = np.fromfile(f, np.uint8, N).reshape(2048, 2048)
        f.seek(hlen + 5*N); ws   = np.fromfile(f, '>i2', N).reshape(2048, 2048)
    return struct.unpack('>5i', h[hlen-20:hlen]), elev, mask, ws

files = sorted(glob.glob(os.path.join(CACHE, '**', '*.tdh'), recursive=True))
meta = []
for p in files:
    with open(p, 'rb') as f:
        hlen = os.path.getsize(p) - 8 * N
        f.seek(hlen - 20)
        t5 = struct.unpack('>5i', f.read(20))
    meta.append((p, t5[0], t5[1]))

def col_runs(watercol):
    idx = np.nonzero(watercol)[0]
    if idx.size == 0: return []
    brk = np.nonzero(np.diff(idx) > 1)[0]
    return [(int(r[0]), int(r[-1])) for r in np.split(idx, brk + 1)]

for wx, wz, tag in TARGETS:
    hit = [(p, oi, oj) for (p, oi, oj) in meta if oi <= wz < oi + 2048 and oj <= wx < oj + 2048]
    if not hit:
        print('[%s] x=%d z=%d: v32无盘覆盖!' % (tag, wx, wz)); continue
    p, oi, oj = hit[0]
    row = wz - oi; col = wx - oj
    tail5, elev, mask, ws = read_any(p)
    stamped = ws != SENT
    wsm = np.where(stamped, ws, 0).astype(np.float64) / 8.0
    water = stamped & (wsm > elev + 0.5)
    film = mask.astype(np.float64) * 24.0 / 255.0
    r0 = max(0, row - 25); r1 = min(2048, row + 26)
    c0 = max(0, col - 25); c1 = min(2048, col + 26)
    print('[%s] x=%d z=%d -> 盘%s oj=%d oi=%d 盘内(col=%d,row=%d)' % (tag, wx, wz, os.path.basename(p), oj, oi, col, row))
    win_w = water[r0:r1, c0:c1]; win_f = film[r0:r1, c0:c1]; win_e = elev[r0:r1, c0:c1].astype(np.float64)
    print('  窗51x51: 水格=%d(%.0f%%) water run均值/列=%.1f 列向缝数=%d' % (
        int(win_w.sum()), 100.0 * float(win_w.mean()),
        float(np.mean([len(col_runs(win_w[:, j])) for j in range(win_w.shape[1])])),
        int(sum(max(0, len(col_runs(win_w[:, j])) - 1) for j in range(win_w.shape[1])))))
    if win_w.any():
        print('  窗内wsm=%s elev=%s 水深p50=%.1f' % (
            np.percentile(wsm[r0:r1, c0:c1][win_w], [50]).round(1), np.percentile(win_e[win_w], [50]).round(1),
            float(np.median((wsm[r0:r1, c0:c1] - win_e)[win_w]))))
    print('  窗内dry film p25/50/75 = %s m' % (np.percentile(win_f[~win_w], [25, 50, 75]).round(2) if (~win_w).any() else 'n/a'))
    lines = []
    for r in range(r0, r1):
        s = ''
        for c in range(c0, c1):
            if water[r, c]: s += '#'
            elif film[r, c] > 1.5: s += 'o'
            else: s += '.'
        lines.append(s)
    print('  渲染(col→x, row→z, 左上=(%d,%d)): ' % (c0, r0))
    for i, ln in enumerate(lines):
        mark = ' <-- 靶点' if (r0 + i) == row else ''
        print('   %s%s' % (ln, mark))
    print()