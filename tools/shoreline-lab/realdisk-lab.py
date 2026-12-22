# -*- coding: utf-8 -*-
# realdisk-lab v5 (2026-12-12): v4单河迹50列断, 双错: 漂移阈25写死(拐弯即断)+
#   自指错误(用水带重叠当追踪锚, 水位锯齿恰会切断水带=被测现象干扰测量工具).
# v5: 锚=河芯带(mask>=140刻蚀走廊, 不依赖水位); 多起点全盘扫描(每列最宽芯带起跳,
#   visited列去重)取全局最长迹; 原/转置两方向都试胜出; 漂移阈自适应max(30,0.6x带宽);
#   迹上每列取与芯带重叠最大的水带, 截最长连续有水段(>=100列控制门).
# 测量: 位移直方图(对照v29签名0x38/-1x16/-2x14/-3x3)/尖点/岸坡/台阶邻近vs远离|d1|/
#       宽-小数相关/世界坐标/PNG/v30 A/B(头长自适应, fmt6整米fmt7+八分之一米).
import numpy as np, struct, os, glob, sys, zlib

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
SEEDHEX = 'fa21cf3b2db81b9'
OUT = r'D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools\shoreline-lab\out'
N = 2048 * 2048; SENT = -32768

def tiles_for(ver):
    return sorted(glob.glob(os.path.join(CACHE, ver, 'tile-2048-halo-128', 'seed-' + SEEDHEX, '**', '*.tdh'), recursive=True))

def read_any(path):
    # 头长自适应: v29(fmt6)=77B, v30/v31更长; 五数组布局跨代同构
    hlen = os.path.getsize(path) - 8 * N
    if hlen < 77 or hlen > 160: raise IOError(f'头长异常{hlen}: {path}')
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

def bank_stats(b, label):
    d1 = np.diff(b); d2 = np.abs(np.diff(d1))
    u, c = np.unique(d1, return_counts=True)
    hist = ' '.join(f'{int(a)}x{int(cn)}' for a, cn in zip(u, c))
    print(f'{label:4s} 尖点(|d2|>=3)={int((d2 >= 3).sum()):3d} 最大缺口={float(np.abs(d1).max()):.0f}px')
    print(f'{"":4s} 位移直方图: {hist[:120]}')
    return d1

def write_png(path, rgb):
    h, w, _ = rgb.shape
    raw = b''.join(b'\x00' + rgb[i].tobytes() for i in range(h))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))

tl31 = tiles_for('v31')
if not tl31: print('v31 无 tile'); sys.exit(1)
target = next((p for p in tl31 if os.path.basename(p) == '-1_2.tdh'), tl31[0])
hdr, elev, mask, ws = read_any(target)
print(f"靶 {os.path.basename(target)} fmt={hdr['fmt']} algo={hdr['algo']} 头{hdr['hlen']}B 尾={hdr['tail5']}")

stamped = ws != SENT
wsm = np.where(stamped, ws, 0).astype(np.float64) / 8.0   # v31 ws=八分之一米
water = stamped & (wsm > elev + 0.5)
core = stamped & (mask >= 140)                             # 河芯=刻蚀走廊

def multi_start(core_runs):
    visited = set(); traces = []
    def trace(j0, s0, e0, d):
        # 双向walk: 每步取与当前芯带垂直重叠最大的芯带; 漂移超 max(30,0.6x带宽) 断
        path = [(j0, s0, e0)]; j = j0 + d
        while 0 <= j < 2048:
            ps, pe = path[-1][1], path[-1][2]
            best, bov = None, 0
            for (s2, e2) in core_runs[j]:
                ov = min(pe, e2) - max(ps, s2) + 1
                if ov > bov: bov, best = ov, (s2, e2)
            if best is None: break
            if abs((best[0] + best[1]) - (ps + pe)) / 2.0 > max(30.0, 0.6 * (pe - ps + 1)): break
            path.append((j, best[0], best[1])); j += d
        return path
    for j in range(2048):
        if j in visited or not core_runs[j]: continue
        s0, e0 = max(core_runs[j], key=lambda r: r[1] - r[0])
        R = trace(j, s0, e0, +1); L = trace(j, s0, e0, -1)
        full = L[::-1][1:] + R
        traces.append(full)
        visited.update(p[0] for p in full)
    return traces

cands = []
for nm, F in [('原', dict(elev=elev, water=water, core=core, wsm=wsm, flip=False)),
              ('转置', dict(elev=elev.T, water=water.T, core=core.T, wsm=wsm.T, flip=True))]:
    cruns = [col_runs(F['core'], j) for j in range(2048)]
    trs = multi_start(cruns)
    trs.sort(key=len, reverse=True)
    top5 = [len(t) for t in trs[:5]]
    cands.append((nm, F, trs, top5))
    print(f'方向[{nm}] 迹数{len(trs)} top5长度{top5}')

best = max(cands, key=lambda c: (len(c[2][0]) if c[2] else 0))
nm, F, trs, top5 = best
if not trs or len(trs[0]) < 120:
    print('控制门: 最长迹<120, 诊断: ' + str([(c[0], c[3]) for c in cands])); sys.exit(1)
trace = trs[0]
print(f'胜出[{nm}] 迹长{len(trace)} 列[{trace[0][0]},{trace[-1][0]}]')

# 迹上取水带: 与芯带重叠最大的 water 带; 截最长连续有水段
wruns = [col_runs(F['water'], j) for j in range(2048)]
wrec = []
for (j, cs, ce) in trace:
    wb, bov = None, 0
    for (s2, e2) in wruns[j]:
        ov = min(ce, e2) - max(cs, s2) + 1
        if ov > bov: bov, wb = ov, (s2, e2)
    if wb: wrec.append((j, wb[0], wb[1]))
    else:  wrec.append((j, None, None))
seg, i = [], 0
while i < len(wrec):
    if wrec[i][1] is None: i += 1; continue
    k = i
    while k < len(wrec) and wrec[k][1] is not None: k += 1
    if k - i > len(seg): seg = wrec[i:k]
    i = k
if len(seg) < 100: print(f'控制门: 有效水段{len(seg)}<100'); sys.exit(1)
print(f'水段: {len(seg)}/{len(trace)}列')

jj = np.array([r[0] for r in seg])
top = np.array([r[1] for r in seg])
bot = np.array([r[2] for r in seg])
width = bot - top + 1
print(f'河宽: 中位{np.median(width):.0f} 范围[{width.min()},{width.max()}]')

E, W = F['elev'], F['wsm']
rc = (top + bot) // 2
wsC = W[rc, jj]; dep = wsC - E[rc, jj]
print(f'中线水位{wsC.min():.1f}~{wsC.max():.1f}m 水深中位{np.median(dep):.1f}m')

d1t = bank_stats(top, '顶岸')
d1b = bank_stats(bot, '底岸')

# [max问b] 尖点位置与间距分布 (瓣间距量级)
pos = set()
for arr in (top, bot):
    dd2 = np.abs(np.diff(np.diff(arr)))
    for i in np.nonzero(dd2 >= 3)[0]:
        pos.add(int(jj[min(int(i) + 2, len(jj) - 1)]))
pos = sorted(pos)
if len(pos) >= 3:
    sp = np.diff(pos)
    print(f'尖点{len(pos)}个 间距: 中位{np.median(sp):.0f} P10 {np.percentile(sp,10):.0f} P90 {np.percentile(sp,90):.0f} 最小{int(sp.min())} 最大{int(sp.max())}')
sl = []
for k in range(0, len(seg), 3):
    t = int(top[k]); j = int(jj[k])
    r0 = max(0, t - 6); r1 = min(2047, t + 6)
    if r1 > r0: sl.append(abs(int(E[r0, j]) - int(E[r1, j])) / (r1 - r0))
sl = np.array(sl)
print(f'实测岸坡: 中位{np.median(sl):.3f} (P25 {np.percentile(sl,25):.3f} P75 {np.percentile(sl,75):.3f}) m/块 -> 量化锯齿预测幅 1/坡~{1/max(np.median(sl),1e-6):.1f}块')

lvl = np.floor(wsC)
stepc = jj[1:][np.diff(lvl) != 0]
near = np.zeros(len(seg) - 1, bool)
for x in stepc:
    k = int(x) - int(jj[0])
    near[max(0, k-2):min(len(near), k+3)] = True
at, ab = np.abs(d1t), np.abs(d1b)
print(f'水位台阶列{stepc.size} | 顶岸|d1|: 邻近{at[near].mean():.2f} vs 远离{at[~near].mean():.2f} (比{at[near].mean()/max(at[~near].mean(),1e-9):.1f}x) | 底岸: {ab[near].mean():.2f} vs {ab[~near].mean():.2f} (比{ab[near].mean()/max(ab[~near].mean(),1e-9):.1f}x)')

frac = wsC - lvl
if frac.std() > 1e-6 and width.std() > 1e-6:
    print(f'宽度 vs 水位小数 r={float(np.corrcoef(width.astype(float), frac)[0,1]):+.2f}')

oi, oj = hdr['tail5'][0], hdr['tail5'][1]   # originI=z原点, originJ=x原点
midr = int((top.min() + bot.max()) // 2)
if F['flip']: print(f'世界: 河沿z z∈[{oi+jj[0]},{oi+jj[-1]}] x≈{oj+midr} -> /tp {oj+midr} ~ {oi+jj[0]} (对不上则行列互换)')
else:          print(f'世界: 河沿x x∈[{oj+jj[0]},{oj+jj[-1]}] z≈{oi+midr} -> /tp {oj+jj[0]} ~ {oi+midr} (对不上则行列互换)')

pad = 24
r0 = max(0, int(top.min()) - pad); r1 = min(2048, int(bot.max()) + pad + 1)
c0, c1 = int(jj[0]), int(jj[-1]) + 1
s = 1
while (c1 - c0) // s > 1300 or (r1 - r0) // s > 800: s += 1
Es = E[r0:r1:s, c0:c1:s].astype(float)
Ws = F['wsm'][r0:r1:s, c0:c1:s]
Wt = F['water'][r0:r1:s, c0:c1:s]
h, w = Es.shape
rgb = np.empty((h, w, 3), np.uint8)
land = Es[~Wt]
if land.size < 10: land = Es.ravel()
lo, hi = np.percentile(land, 5), np.percentile(land, 95)
g = np.clip((Es - lo) / max(hi - lo, 1e-6), 0, 1)
rgb[..., 0] = (110 + 95 * g).astype(np.uint8); rgb[..., 1] = rgb[..., 0]; rgb[..., 2] = rgb[..., 0]
d = np.clip(Ws - Es, 0, 6) / 6.0
wet = Wt & (Ws > Es)
rgb[wet] = np.stack([(40 + 120 * d), (90 + 60 * d), (190 - 40 * d)], -1).astype(np.uint8)[wet]
for k in range(len(seg)):
    rx = (jj[k] - c0) // s; ry1 = (top[k] - r0) // s; ry2 = (bot[k] - r0) // s
    if 0 <= rx < w:
        if 0 <= ry1 < h: rgb[ry1, rx] = (255, 70, 70)
        if 0 <= ry2 < h: rgb[ry2, rx] = (70, 255, 70)
for x in stepc:
    rx = (int(x) - c0) // s
    if 0 <= rx < w: rgb[0:min(3, h), rx] = (60, 60, 200)
jumpc = jj[1:][(np.abs(d1t) >= 2) | (np.abs(d1b) >= 2)]
if len(jumpc) >= 3:
    sj = np.diff(jumpc)
    print(f'跳变列{len(jumpc)}个 间距: 中位{np.median(sj):.0f} P10 {np.percentile(sj,10):.0f} P90 {np.percentile(sj,90):.0f} 最小{int(sj.min())} 最大{int(sj.max())}')
for x in jumpc:
    rx = (int(x) - c0) // s
    if 0 <= rx < w: rgb[0:min(3, h), rx] = (230, 200, 30)
png = os.path.join(OUT, 'realdisk-v31-single.png')
write_png(png, rgb)
print(f'PNG={png} (步长{s} 红线=顶岸 绿线=底岸 蓝杠=台阶列 黄杠=跳变列)')

tl30 = tiles_for('v30')
same = [p for p in tl30 if os.path.basename(p) == os.path.basename(target)]
if same:
    try:
        h30, e30, m30, w30 = read_any(same[0])
        print(f"v30: fmt={h30['fmt']} algo={h30['algo']} 头{h30['hlen']}B")
        st30 = w30 != SENT
        sc30 = 8 if h30['fmt'] >= 7 else 1
        w30m = np.where(st30, w30, 0).astype(np.float64) / sc30
        wat30 = st30 & (w30m > e30 + 0.5)
        if F['flip']: wat30 = wat30.T
        t30 = np.zeros(len(seg), int); have = np.zeros(len(seg), bool)
        for k in range(len(seg)):
            cand = col_runs(wat30, int(jj[k]))
            if not cand: continue
            ps, pe = int(top[k]), int(bot[k])
            bb, bov = None, 0
            for (s2, e2) in cand:
                ov = min(pe, e2) - max(ps, s2) + 1
                if ov > bov: bov, bb = ov, (s2, e2)
            if bb is None: bb = max(cand, key=lambda r: r[1] - r[0])
            t30[k] = bb[0]; have[k] = True
        if have.sum() > 50:
            dif = t30[have] - top[have]
            u, c = np.unique(dif, return_counts=True)
            print(f'v30 A/B: 共同列{int(have.sum())}/{len(seg)} 顶岸差: ' + ' '.join(f'{int(a)}x{int(cn)}' for a, cn in zip(u, c)))
            d30 = np.diff(t30[have])
            u2, c2 = np.unique(d30, return_counts=True)
            print('v30顶岸位移直方图: ' + ' '.join(f'{int(a)}x{int(cn)}' for a, cn in zip(u2, c2))[:120])
            print('(v29签名参照: 0x38/-1x16/-2x14/-3x3)')
        else: print('v30 A/B: 该段无水')
    except Exception as ex:
        print('v30 A/B 失败: ' + str(ex))
else: print('v30 无同tile')