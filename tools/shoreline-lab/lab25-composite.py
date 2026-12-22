# -*- coding: utf-8 -*-
# lab25-composite.py (2026-12-14): 软阈值复合场主体 — 水面延伸 + 现成 0.5m 消费规则
# U块结论: mask 非距离编码(法源 encodeWaterMask = max(channelProfile*(0.55+0.45*load), lakeDepth/24), 24系数只属湖深路);
# 尾巴膜(mask>0 & ~stamped) = 72652格, 100% 贴水(21格内), deficit p50=1.25m.
# 设计: ws 邻域 max-wave 延伸进膜域(cap 8格), 新水 = 膜格 (延伸水面-elev > 0.5) — 复用消费端现成阈值, 零新旋钮.
# 变体: V0 cap8/mask>=1, V1 cap8/mask>=10, V2 cap4/mask>=1, V3 V0+P中值滤波3.
# 判据: 缝闭合(gap cells/instances 降) 且不造新缝 且 渲染无麻点 且 湖缘不涨 且 远场零泛洪.
import numpy as np, struct, os, glob

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
N = 2048 * 2048; SENT = -32768
OJ, OI = 3584, -2560
FUSED = [(5047,-2217),(5042,-2169),(4471,-1897),(5030,-2116),(5439,-2506),(5380,-2455),
         (5137,-2212),(4990,-2104),(3819,-1621),(4484,-1797),(5426,-2419)]
SEP   = [(3725,-1662),(5096,-2183),(4493,-1860),(5165,-2253),(5146,-2234),(5505,-2509)]
NONE_ = [(5373,-2412),(3739,-1619),(3682,-1609),(4769,-1941),(5463,-2530),(3941,-1648),
         (4863,-2069),(5494,-2486)]
WINDOWS = [('F-x5047',5047,-2217),('F-x4471',4471,-1897),('F-x5380',5380,-2455),
           ('S-x5165',5165,-2253),('N-x4769',4769,-1941),('X-x3725',3725,-1662),
           ('LAKE',4142,-1764),('ORD',4600,-1900)]

def read_any(path):
    hlen = os.path.getsize(path) - 8 * N
    with open(path, 'rb') as f:
        h = f.read(hlen)
        f.seek(hlen);       elev = np.fromfile(f, '>i2', N).reshape(2048, 2048)
        f.seek(hlen + 4*N); mask = np.fromfile(f, np.uint8, N).reshape(2048, 2048)
        f.seek(hlen + 5*N); ws   = np.fromfile(f, '>i2', N).reshape(2048, 2048)
    return struct.unpack('>5i', h[hlen-20:hlen]), elev, mask, ws

files = [p for p in glob.glob(os.path.join(CACHE, '**', '*.tdh'), recursive=True) if (os.sep + 'v32' + os.sep) in p]
target = next(p for p in files if os.path.basename(p) == '-1_2.tdh')
tail5, elev, mask, ws = read_any(target)
stamped = ws != SENT
wsm = np.where(stamped, ws, 0).astype(np.float32) / 8.0
water_old = stamped & (wsm > elev + 0.5)
print('[0] 盘=-1_2 water_old=%d 膜域=%d' % (int(water_old.sum()), int(((mask>0)&(~stamped)).sum())))

def propagate(film, cap):
    # max-wave: 每轮把邻域最大水位填进尚未填充的膜格, cap 轮 = 离水 cap 格内
    w = np.where(stamped, wsm, np.float32(-9999.0))
    for _ in range(cap):
        src = w
        m = w.copy()
        m[1:, :]  = np.maximum(m[1:, :],  src[:-1, :])
        m[:-1, :] = np.maximum(m[:-1, :], src[1:, :])
        m[:, 1:]  = np.maximum(m[:, 1:],  src[:, :-1])
        m[:, :-1] = np.maximum(m[:, :-1], src[:, 1:])
        fill = film & (w <= -9000) & (m > -9000)
        if not fill.any(): break
        w[fill] = m[fill]
    return w

def gap_census(water):
    # 逐列: 相邻水 run 间 1-6 格旱缝的实例数与格数(全局缝指标, 新旧同尺对比)
    inst = np.zeros(7, int); cells = 0
    Wi = water.astype(np.int8)
    for j in range(2048):
        ext = np.concatenate(([0], Wi[:, j], [0]))
        dd = np.diff(ext)
        st = np.nonzero(dd == 1)[0]; en = np.nonzero(dd == -1)[0]
        for a, b in zip(en[:-1], st[1:]):
            g = int(b - a)
            if 1 <= g <= 6:
                cells += g; inst[g] += 1
    return cells, inst

def site_stat(water, x, z):
    c = x - OJ; r0 = z - OI
    ext = np.concatenate(([0], water[:, c].astype(np.int8), [0]))
    dd = np.diff(ext)
    st = np.nonzero(dd == 1)[0]; en = np.nonzero(dd == -1)[0]
    loc = [(int(a), int(b)) for a, b in zip(st, en) if b > r0 - 60 and a < r0 + 60]
    if len(loc) < 2: return len(loc), 0
    gap = sum(int(a2 - b1) for (a1, b1), (a2, b2) in zip(loc[:-1], loc[1:]))
    return len(loc), gap

def dilate3(a):
    for _ in range(3):
        b = a.copy()
        b[1:, :]  |= a[:-1, :]
        b[:-1, :] |= a[1:, :]
        b[:, 1:]  |= a[:, :-1]
        b[:, :-1] |= a[:, 1:]
        a = b
    return a

base_cells, base_inst = gap_census(water_old)
print('[1] 基线 gap: cells=%d inst(1..6)=%s' % (base_cells, base_inst[1:7].tolist()))
near_old = dilate3(water_old)

variants = [('V0', 8, 1, False), ('V1', 8, 10, False), ('V2', 4, 1, False), ('V3', 8, 1, True)]
results = {}
for name, cap, mmin, med in variants:
    film = (mask >= mmin) & (~stamped)
    w = propagate(film, cap)
    P = w - elev
    if med:
        # 3x3 中值滤波 P(仅膜域), 压整米量化麻点
        Pnan = np.where(film & (w > -9000), P, np.float32(np.nan))
        stack = [Pnan]
        for sr, sc in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            Q = np.full_like(Pnan, np.nan)
            r0s, r1s = max(0, sr), min(2048, 2048 + sr)
            c0s, c1s = max(0, sc), min(2048, 2048 + sc)
            Q[r0s:r1s, c0s:c1s] = Pnan[r0s - sr:r1s - sr, c0s - sc:c1s - sc]
            stack.append(Q)
        Med = np.nanmedian(np.stack(stack), axis=0)
        MedF = np.where(np.isnan(Med), np.float32(-99.0), Med)
        new = film & (w > -9000) & (MedF > 0.5)
    else:
        new = film & (w > -9000) & (P > 0.5)
    water_new = water_old | new
    cells, inst = gap_census(water_new)
    far = int((new & ~near_old).sum())
    merges = [0, 0, 0]
    for gi, group in enumerate((FUSED, SEP, NONE_)):
        for x, z in group:
            n0, _ = site_stat(water_old, x, z)
            n1, _ = site_stat(water_new, x, z)
            if n0 >= 2 and n1 <= 1: merges[gi] += 1
    results[name] = (water_new, new)
    print('[2] %s: water %d(+%d) | gap cells %d->%d inst %s->%s | 远场泛洪 %d | 合并 F%d/S%d/N%d' % (
        name, int(water_new.sum()), int(new.sum()), base_cells, cells,
        base_inst[1:7].tolist(), inst[1:7].tolist(), far, merges[0], merges[1], merges[2]))

w0 = results['V0'][0]
print('[3] V0 逐站 (runs/gap 旧->新):')
for key, group in (('F', FUSED), ('S', SEP), ('N', NONE_)):
    row = []
    for x, z in group:
        n0, g0 = site_stat(water_old, x, z)
        n1, g1 = site_stat(w0, x, z)
        row.append('x%d:%d/%d->%d/%d' % (x, n0, g0, n1, g1))
    print('    %s: %s' % (key, '  '.join(row)))

def render(tag, x, z, wnew, W=60, H=30):
    c0 = x - OJ - W // 2; r0 = z - OI - H // 2
    print('--- %s (x%d z%d) #=旧水 o=新水 .=旱 ---' % (tag, x, z))
    for r in range(max(0, r0), min(2048, r0 + H)):
        line = []
        for c in range(max(0, c0), min(2048, c0 + W)):
            if water_old[r, c]: line.append('#')
            elif wnew[r, c]: line.append('o')
            else: line.append('.')
        print(''.join(line))

print('[4] V0 渲染:')
for tag, x, z in WINDOWS:
    render(tag, x, z, w0)
w3 = results['V3'][0]
print('[5] V3 渲染(中值滤波)两窗:')
render('V3-F-x5047', 5047, -2217, w3)
render('V3-ORD', 4600, -1900, w3)