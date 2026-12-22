# -*- coding: utf-8 -*-
# zoom-lab.py (2026-12-12): v5真盘判决的放大取证 (不改测量, 只加证据)
# ①复刻v5迹 -> 控制门: 逐位复现 v5回执(胜出[原] 迹长1856 列[95,1949])
# ②尖点 vs 弯道曲率归因: >=2x 尖点坐弯道盖章折角(修法B曲率耦合对症);
#    ~1x 尖点均匀分布(修法C子块抗锯齿对症) -- max拍板A/B/C前的最后判据
# ③最大缺口top3世界坐标(/tp点) ④stride=1放大三联PNG(青线=缺口列 红绿=两岸 黄点=尖点)
import numpy as np, struct, os, glob, sys, zlib

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
SEEDHEX = 'fa21cf3b2db81b9'
OUT = r'D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools\shoreline-lab\out'
N = 2048 * 2048; SENT = -32768

def read_any(path):
    hlen = os.path.getsize(path) - 8 * N
    if hlen < 77 or hlen > 160: raise IOError(f'头长异常{hlen}')
    with open(path, 'rb') as f:
        h = f.read(hlen)
        f.seek(hlen);       elev = np.fromfile(f, '>i2', N).reshape(2048, 2048)
        f.seek(hlen + 4*N); mask = np.fromfile(f, np.uint8, N).reshape(2048, 2048)
        f.seek(hlen + 5*N); ws   = np.fromfile(f, '>i2', N).reshape(2048, 2048)
    return dict(fmt=struct.unpack('>i', h[4:8])[0], algo=struct.unpack('>i', h[8:12])[0],
                hlen=hlen, tail5=struct.unpack('>5i', h[hlen-20:hlen])), elev, mask, ws

def col_runs(wet, j):
    idx = np.nonzero(wet[:, j])[0]
    if idx.size == 0: return []
    brk = np.nonzero(np.diff(idx) > 1)[0]
    return [(int(s[0]), int(s[-1])) for s in np.split(idx, brk + 1)]

def write_png(path, rgb):
    h, w, _ = rgb.shape
    raw = b''.join(b'\x00' + rgb[i].tobytes() for i in range(h))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))

tl = sorted(glob.glob(os.path.join(CACHE, 'v31', 'tile-2048-halo-128', 'seed-' + SEEDHEX, '**', '*.tdh'), recursive=True))
target = next(p for p in tl if os.path.basename(p) == '-1_2.tdh')
hdr, elev, mask, ws = read_any(target)
print(f"靶 {os.path.basename(target)} fmt={hdr['fmt']} algo={hdr['algo']} 头{hdr['hlen']}B")

stamped = ws != SENT
wsm = np.where(stamped, ws, 0).astype(np.float64) / 8.0   # v31 ws=八分之一米
water = stamped & (wsm > elev + 0.5)
core = stamped & (mask >= 140)                             # 河芯=刻蚀走廊

def multi_start(cruns):
    # v5逐字复刻: 每列最宽芯带起跳, 双向walk取垂直重叠最大芯带, 漂移阈max(30,0.6x带宽)
    visited = set(); traces = []
    def trace(j0, s0, e0, d):
        path = [(j0, s0, e0)]; j = j0 + d
        while 0 <= j < 2048:
            ps, pe = path[-1][1], path[-1][2]
            best, bov = None, 0
            for (s2, e2) in cruns[j]:
                ov = min(pe, e2) - max(ps, s2) + 1
                if ov > bov: bov, best = ov, (s2, e2)
            if best is None: break
            if abs((best[0] + best[1]) - (ps + pe)) / 2.0 > max(30.0, 0.6 * (pe - ps + 1)): break
            path.append((j, best[0], best[1])); j += d
        return path
    for j in range(2048):
        if j in visited or not cruns[j]: continue
        s0, e0 = max(cruns[j], key=lambda r: r[1] - r[0])
        R = trace(j, s0, e0, +1); L = trace(j, s0, e0, -1)
        full = L[::-1][1:] + R
        traces.append(full); visited.update(p[0] for p in full)
    return traces

frames = []
for nm, fl in [('原', False), ('转置', True)]:
    E = elev.T if fl else elev
    Wt = water.T if fl else water
    C = core.T if fl else core
    cruns = [col_runs(C, j) for j in range(2048)]
    trs = multi_start(cruns); trs.sort(key=len, reverse=True)
    frames.append((nm, fl, E, Wt, trs))
    print(f'方向[{nm}] 迹数{len(trs)} 最长{len(trs[0]) if trs else 0}')

nm, fl, E, Wt, trs = max(frames, key=lambda f: (len(f[4][0]) if f[4] else 0))
trace = trs[0]
if not fl and not (len(trace) == 1856 and trace[0][0] == 95 and trace[-1][0] == 1949):
    print(f'控制门: 重放失配 len={len(trace)} 列[{trace[0][0]},{trace[-1][0]}] != v5回执1856/[95,1949]'); sys.exit(1)
print(f'重放OK[{nm}]: 迹长{len(trace)}')

Ws = wsm.T if fl else wsm
wruns = [col_runs(Wt, j) for j in range(2048)]
wrec = []
for (j, cs, ce) in trace:
    wb, bov = None, 0
    for (s2, e2) in wruns[j]:
        ov = min(ce, e2) - max(cs, s2) + 1
        if ov > bov: bov, wb = ov, (s2, e2)
    wrec.append((j, wb[0], wb[1]) if wb else (j, None, None))
seg, i = [], 0
while i < len(wrec):
    if wrec[i][1] is None: i += 1; continue
    k = i
    while k < len(wrec) and wrec[k][1] is not None: k += 1
    if k - i > len(seg): seg = wrec[i:k]
    i = k
if len(seg) < 100: print('控制门: 水段<100'); sys.exit(1)
n = len(seg)
jj = np.array([r[0] for r in seg]); top = np.array([r[1] for r in seg]); bot = np.array([r[2] for r in seg])
print(f'水段{n}列')

d1t = np.diff(top); d1b = np.diff(bot)
pos = set()
for arr in (top, bot):
    dd2 = np.abs(np.diff(np.diff(arr)))
    for i in np.nonzero(dd2 >= 3)[0]:
        pos.add(int(jj[min(int(i) + 2, n - 1)]))
pos = sorted(pos)

# 尖点 vs 弯道曲率 (平滑中线二阶差分)
mid = (top + bot) / 2.0
sm = np.convolve(mid, np.ones(15) / 15.0, mode='same')
curv = np.zeros(n); curv[1:-1] = np.abs(sm[2:] - 2 * sm[1:-1] + sm[:-2])
idxmap = {int(v): i for i, v in enumerate(jj)}
cm = np.zeros(n, bool)
for p in pos:
    if p in idxmap: cm[idxmap[p]] = True
inner = np.zeros(n, bool); inner[2:-2] = True
cc, oc = curv[cm & inner], curv[~cm & inner]
print(f'尖点{len(pos)}个 | 弯道曲率: 尖点处{cc.mean():.3f} vs 非尖点{oc.mean():.3f} (比{cc.mean() / max(oc.mean(), 1e-9):.1f}x)')
print('判读: >=2x 尖点坐弯道盖章折角(B曲率耦合对症); ~1x 尖点均匀(C子块抗锯齿对症)')

oi, oj = hdr['tail5'][0], hdr['tail5'][1]   # originI=z原点, originJ=x原点
mag = np.abs(d1t) + np.abs(d1b)
top3 = np.argsort(mag)[-3:][::-1]
crop_params = []
for rank, k in enumerate(top3):
    jcol = int(jj[k + 1]); mz = int(mid[k])
    s = f'/tp {oi + jcol} ~ {oj + mz}' if fl else f'/tp {oj + jcol} ~ {oi + mz}'
    print(f'缺口#{rank+1}: 列{jcol} 跳变幅度={mag[k]:.0f} -> {s} (对不上则互换)')
    crop_params.append((jcol, k))

def render_crop(jcol, k):
    c0 = max(0, jcol - 45); c1 = min(2048, jcol + 46)
    r0 = max(0, int(top[k]) - 30); r1 = min(2048, int(bot[k]) + 31)
    Es = E[r0:r1, c0:c1].astype(float)
    Wss = Ws[r0:r1, c0:c1]; Wts = Wt[r0:r1, c0:c1]
    h, w = Es.shape
    rgb = np.empty((h, w, 3), np.uint8)
    land = Es[~Wts]
    if land.size < 10: land = Es.ravel()
    lo, hi = np.percentile(land, 5), np.percentile(land, 95)
    g = np.clip((Es - lo) / max(hi - lo, 1e-6), 0, 1)
    rgb[..., 0] = (110 + 95 * g).astype(np.uint8); rgb[..., 1] = rgb[..., 0]; rgb[..., 2] = rgb[..., 0]
    d = np.clip(Wss - Es, 0, 6) / 6.0
    wet = Wts & (Wss > Es)
    rgb[wet] = np.stack([(40 + 120 * d), (90 + 60 * d), (190 - 40 * d)], -1).astype(np.uint8)[wet]
    cx = jcol - c0
    if 0 <= cx < w: rgb[:, cx] = (0, 255, 255)          # 青线=缺口列
    for m in range(n):
        c = int(jj[m])
        if c0 <= c < c1:
            rx = c - c0
            t_, b_ = int(top[m]) - r0, int(bot[m]) - r0
            if 0 <= t_ < h: rgb[t_, rx] = (255, 70, 70)
            if 0 <= b_ < h: rgb[b_, rx] = (70, 255, 70)
    for p in pos:
        if c0 <= p < c1: rgb[0:min(2, h), p - c0] = (230, 200, 30)
    return rgb

crops = [render_crop(jc, k) for jc, k in crop_params]
H = max(c.shape[0] for c in crops)
SEP = 6
Wt_ = sum(c.shape[1] for c in crops) + SEP * (len(crops) - 1)
canvas = np.full((H, Wt_, 3), 255, np.uint8)
x = 0
for c in crops:
    canvas[:c.shape[0], x:x + c.shape[1]] = c
    x += c.shape[1] + SEP
png = os.path.join(OUT, 'realdisk-v31-zoom.png')
write_png(png, canvas)
print(f'PNG={png} (青线=缺口列 红线=顶岸 绿线=底岸 黄点=尖点列, 三联=缺口top3, stride=1原比例)')