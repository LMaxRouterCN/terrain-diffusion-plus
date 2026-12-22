# -*- coding: utf-8 -*-
# lab19-film.py (2026-12-14): 洪泛薄膜砂浆(谷底连续底场)封缝可行性 — smax复活案闸门实验
# 依据: encodeWaterMask = max(channel项, lakeDepth/24)*255 (FRN L282-288) → 旱格channel=0,
#       film = mask/255*24 = 该格到溢流面(填充面)的深度, 精确反演, 无需重跑优先级洪泛。
# 假说: 缝格与岸环带薄膜厚(1.7-2.3m), 若存在阈值tau使薄膜成连续浅水砂浆, 岸线外轮廓=薄膜等值线
#       (板子图景: 岸线=连续势场等值线), 带union台阶沉入水下成为河底地形, 扇瓣从岸线上消失。
# 闸门: tau扫描 x 近水6格门控: 旧缝覆盖率 / 新水格数 / 贴岸率(8邻接原水比例, 低=散点=lab17死法) / 远场风险
import numpy as np, struct, os, glob

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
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

def census(water):
    gapn = {g: 0 for g in range(1, 7)}
    sliver = np.zeros(water.shape, bool)
    for c in range(water.shape[1]):
        idx = np.nonzero(water[:, c])[0]
        if idx.size < 2: continue
        brk = np.nonzero(np.diff(idx) > 1)[0]
        runs = np.split(idx, brk + 1)
        for a in range(len(runs) - 1):
            e1 = int(runs[a][-1]); s2 = int(runs[a + 1][0])
            g = s2 - e1 - 1
            if 1 <= g <= 6:
                gapn[g] += 1
                sliver[e1+1:s2, c] = True
    return gapn, sliver

def fmt(gapn):
    return ' '.join('w%d=%d' % (g, gapn[g]) for g in range(1, 7))

alltl = sorted(glob.glob(os.path.join(CACHE, '**', '*.tdh'), recursive=True))
v32 = [p for p in alltl if os.sep + 'v32' + os.sep in p]
v31 = [p for p in alltl if os.sep + 'v31' + os.sep in p]
pool = v32 if v32 else v31
if not pool:
    raise SystemExit('no tdh under ' + CACHE)
target = next((p for p in pool if os.path.basename(p) == '-1_2.tdh'), pool[0])
tail5, elev, mask, ws = read_any(target)
print('[0] algo=%s tile=%s' % ('v32' if v32 else 'v31', os.path.basename(target)))
stamped = ws != SENT
wsm = np.where(stamped, ws, 0).astype(np.float64) / 8.0
water = stamped & (wsm > elev + 0.5)
dry = ~stamped
print('[1] water=%d stampedDry=%d' % (int(water.sum()), int((stamped & ~water).sum())))
film = mask.astype(np.float64) * 24.0 / 255.0
for t in (1.0, 1.5, 2.0, 2.5, 3.0):
    m = dry & (film > t)
    print('  dry格film>%.1fm: %d (%.3f%% of tile)' % (t, int(m.sum()), 100.0 * float(m.mean())))
gapn0, sliver0 = census(water)
print('[2] 基线缝总%d: %s' % (sum(gapn0.values()), fmt(gapn0)))
if sliver0.any():
    q = np.percentile(film[sliver0], [25, 50, 75])
    print('  缝格film p25/50/75 = %.2f/%.2f/%.2f m' % (q[0], q[1], q[2]))
near = water.copy()
for _ in range(6):
    near = dilate1(near)
adjw = dilate1(water)
for t in (1.0, 1.5, 2.0, 2.5, 3.0):
    mortar = dry & (film > t) & near
    if not mortar.any():
        print('[tau=%.1f] mortar=0' % t)
        continue
    water2 = water | mortar
    gapn1, _ = census(water2)
    cov = float((sliver0 & water2).sum()) / max(1, int(sliver0.sum()))
    hug = float((mortar & adjw).sum()) / float(mortar.sum())
    print('[tau=%.1f] mortar=%d 贴岸率=%.3f 旧缝覆盖=%.3f 缝总%d: %s' % (t, int(mortar.sum()), hug, cov, sum(gapn1.values()), fmt(gapn1)))