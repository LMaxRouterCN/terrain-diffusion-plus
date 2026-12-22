# -*- coding: utf-8 -*-
# lab16-gapcensus.py (2026-12-13): 缝区人口普查 — smax 填缝可行性两闸门钉死
# 修法: 分治 smax(同河硬 max 防膨胀 / 异河门控软合), 打在盖章合并点, ws 场 k 为米级旋钮.
# 闸门一: 缝格 stamped 率(ws != SENT) — smax 有没有东西可推(零尾巴则需"尾巴延长"变体).
# 闸门二: 缝格 ws 缺额(elev+0.5-wsm)分布 + 两侧水位差 — smax 增益<=k/4 且要求两场接近, 由此定 k.
# 对照: 正常岸环带(距水1环非缝格)同指标 — id 门控按设计保护它们, 此处记录泄漏代价的底.
# 附: 旱格 stamped 率随距水距离(1..8环) = 盖章尾巴存在性剖面.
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
print('[0] tile=%s oj=%d stamped率=%.4f 水格=%d' % (os.path.basename(target), oj, stamped.mean(), int(water.sum())))

# ---------- [1] 缝普查(列向相邻水run对, 宽1-6) ----------
sliver = np.zeros((2048, 2048), bool)
gapn = {g: 0 for g in range(1, 7)}
celln = {g: 0 for g in range(1, 7)}
stamps = {g: 0 for g in range(1, 7)}
defs = {g: [] for g in range(1, 7)}
flank = []
allcells = []
for c in range(2048):
    idx = np.nonzero(water[:, c])[0]
    if idx.size < 2: continue
    brk = np.nonzero(np.diff(idx) > 1)[0]
    runs = np.split(idx, brk + 1)
    for a in range(len(runs) - 1):
        e1 = int(runs[a][-1]); s2 = int(runs[a + 1][0])
        g = s2 - e1 - 1
        if not (1 <= g <= 6): continue
        gapn[g] += 1
        flank.append(abs(float(wsm[e1, c]) - float(wsm[s2, c])))
        for r in range(e1 + 1, s2):
            sliver[r, c] = True
            celln[g] += 1
            allcells.append((r, c))
            if stamped[r, c]:
                stamps[g] += 1
                defs[g].append(float(elev[r, c]) + 0.5 - float(wsm[r, c]))
print('[1] 缝普查(列向相邻水run对, 宽1-6): 宽 | 缝数 | 格数 | stamped% | 缺额p50/p75/p90(m)')
for g in range(1, 7):
    if gapn[g] == 0:
        print('   %d | 0 | -' % g); continue
    pct = 100.0 * stamps[g] / celln[g]
    if defs[g]:
        p50, p75, p90 = np.percentile(np.array(defs[g]), [50, 75, 90])
        print('   %d | %4d缝 | %5d格 | %5.1f%% | %.2f/%.2f/%.2f' % (g, gapn[g], celln[g], pct, p50, p75, p90))
    else:
        print('   %d | %4d缝 | %5d格 | %5.1f%% | 无可推场' % (g, gapn[g], celln[g], pct))
if flank:
    pf = np.percentile(np.array(flank), [50, 75, 90])
    print('[1b] 缝两侧水位差 p50/p75/p90 = %.2f/%.2f/%.2f m (smax增益要求两场接近, 差>>k的缝填不动)' % tuple(pf))
if allcells:
    rc = np.array(allcells)
    print('[1c] 缝格 mask 中位 %d | 缝格总数 %d' % (int(np.median(mask[rc[:, 0], rc[:, 1]])), len(allcells)))

# ---------- [2] 岸对照(距水1环, 非缝格) ----------
ring1 = dilate1(water) & ~water
bank = ring1 & ~sliver
nb = int(bank.sum())
if nb:
    sb = stamped[bank]
    nsb = int(sb.sum())
    line = '[2] 岸对照(距水1环非缝): %d格 stamped %.1f%%' % (nb, 100.0 * nsb / nb)
    if nsb:
        dfb = elev[bank][sb] + 0.5 - wsm[bank][sb]
        pb = np.percentile(dfb, [50, 75, 90])
        line += ' | 缺额p50/p75/p90 %.2f/%.2f/%.2f m | mask中位%d' % (pb[0], pb[1], pb[2], int(np.median(mask[bank])))
    print(line)

# ---------- [3] k标定(缝格全体) ----------
alld = np.array([d for g in range(1, 7) for d in defs[g]], float)
if alld.size:
    p = np.percentile(alld, [50, 75, 90])
    print('[3] 缝格缺额全体: p50/p75/p90 = %.2f/%.2f/%.2f m → k_ws=4x: %.1f/%.1f/%.1f m (壅水上抬=k/4=同值)' % (
        p[0], p[1], p[2], 4 * p[0], 4 * p[1], 4 * p[2]))
    for k in (1.0, 2.0, 4.0, 6.0):
        print('    k=%.1fm → 缺额<k/4(%.2fm)的缝格占 %.1f%%' % (k, k / 4.0, 100.0 * float((alld < k / 4.0).mean())))

# ---------- [4] 距水距离剖面 ----------
print('[4] 距水距离剖面(d | 环格数 | stamped%) — 盖章尾巴存在性:')
prev = water.copy()
for d in range(1, 9):
    cur = dilate1(prev)
    ring = cur & ~prev
    if not ring.any(): break
    print('   %d | %7d | %5.1f%%' % (d, int(ring.sum()), 100.0 * float(stamped[ring].mean())))
    prev = cur