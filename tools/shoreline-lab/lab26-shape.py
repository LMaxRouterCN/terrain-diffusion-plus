# -*- coding: utf-8 -*-
# lab26-shape.py (2026-12-14): max 目标重定义 — 岸线 2D 形状(外弧+内尖角)渲染确认 + 角点定量
# 病灶: union 岸线 = 弧(带端圆头)-角(两弧相交) 交替 = 扇贝边。目标 = 抹平。
# 方法: 4 代表站, 每列主 run(距站点行最近)上下岸线, 中值滤波5压抖动, 相邻列一阶差分的突变(>=4)=角点。
# 渲染: #=水 .=旱 *=角点(上/下岸线通用)。判读: 肉眼确认弧-角结构 = max 说的扇形。
import numpy as np, struct, os, glob

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
N = 2048 * 2048; SENT = -32768
OJ, OI = 3584, -2560

def read_any(path):
    hlen = os.path.getsize(path) - 8 * N
    with open(path, 'rb') as f:
        h = f.read(hlen)
        f.seek(hlen);       elev = np.fromfile(f, '>i2', N).reshape(2048, 2048)
        f.seek(hlen + 4*N); mask = np.fromfile(f, np.uint8, N).reshape(2048, 2048)
        f.seek(hlen + 5*N); ws   = np.fromfile(f, '>i2', N).reshape(2048, 2048)
    return elev, mask, ws

files = [p for p in glob.glob(os.path.join(CACHE, '**', '*.tdh'), recursive=True) if (os.sep + 'v34' + os.sep) in p]
target = next(p for p in files if os.path.basename(p) == '-1_2.tdh')
elev, mask, ws = read_any(target)
stamped = ws != SENT
wsm = np.where(stamped, ws, 0).astype(np.float32) / 8.0
water = stamped & (wsm > elev + 0.5)

SITES = [('F-x5047(四带叠链)', 5047, -2217), ('F-x4471', 4471, -1897),
         ('F-x5380', 5380, -2455), ('S-x5165', 5165, -2253)]

def med5(v):
    if len(v) < 3: return v.copy()
    pad = np.concatenate(([v[0]]*2, v, [v[-1]]*2))
    return np.array([np.median(pad[i:i+5]) for i in range(len(v))])

for tag, x, z in SITES:
    W, H = 90, 44
    c0 = max(0, x - OJ - W // 2); r0 = max(0, z - OI - H // 2)
    r1 = min(2048, r0 + H); c1 = min(2048, c0 + W)
    sub = water[r0:r1, c0:c1]
    srow = z - OI
    tops = np.full(W, np.nan); bots = np.full(W, np.nan)
    for j in range(c0, c1):
        col = np.nonzero(water[:, j])[0]
        if col.size == 0: continue
        brk = np.nonzero(np.diff(col) > 1)[0]
        runs = np.split(col, brk + 1)
        rr = min(runs, key=lambda R: min(abs(R[0] - srow), abs(R[-1] - srow)))
        if abs(rr.mean() - srow) < H:
            tops[j - c0] = rr[0]; bots[j - c0] = rr[-1]
    angs = []
    for name, edge in (('top', tops), ('bot', bots)):
        idx = np.nonzero(~np.isnan(edge))[0]
        if idx.size < 6: continue
        e = med5(edge[idx].astype(float))
        d1 = []; di = []
        for k in range(idx.size - 1):
            if idx[k+1] - idx[k] == 1:
                d1.append(e[k+1] - e[k]); di.append(k)
        d1 = np.array(d1)
        for i in range(len(d1) - 1):
            if abs(d1[i+1] - d1[i]) >= 4.0:
                kk = di[i+1] + 1
                angs.append((name, int(idx[kk]), float(e[kk])))
    print('--- %s (x%d z%d) 水格=%d 角点=%d ---' % (tag, x, z, int(sub.sum()), len(angs)))
    angset = {(int(r) - r0, c) for _, c, r in angs if r0 <= int(r) < r1}
    for r in range(r1 - r0):
        line = []
        for j in range(c1 - c0):
            if (r, j) in angset: line.append('*')
            elif sub[r, j]: line.append('#')
            else: line.append('.')
        print(''.join(line))
    for nm, c, r in angs[:8]:
        print('  角 %s: 盘坐标 x%d z%d' % (nm, c0 + c, OI + int(r)))