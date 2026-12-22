# -*- coding: utf-8 -*-
# lab6-attribution.py (2026-12-13): 扇瓣主源归因四测 — 盖章域 vs 高程量化域
# 证据链(今日): lab 浮点场 + 同款软盘章 + Hermite 平滑中心线 = 0 尖点 (diag4/trial4);
#   真盘 = 137 尖点 (realdisk v5)。主源嫌疑 = 量化场。结构性缺口: lab 量的边是
#   footprint 边 (prof>=0.5), 游戏可见岸是 water 边 (wsm>elev+0.5, 1/8米水位 x 整米
#   高程的交叉) — lab 从没量对边。
# [E1] footprint 边 (stamped 与 mask>0 两口径) 尖点数: 盖章+课程赦免复验。
#      预期 ~0; 若也 ~137 → lab 合成河失真, 课程各向异性翻回主源。
# [E2] water 边尖点数: 对齐 realdisk v5 口径复现 137 + 位移直方图签名校准。
# [E3] 尖点三特征归因: 岸上高程步进(整米)/岸线水位步进(1/8米)/航向二阶变化,
#      对全体基线算命中率与提升比; 密集层(近邻间距<=5)与稀疏尾分开。
# [E4] 合成交叉充分性: 真实横坡 + 水位趋势 + 直线课程, 纯 round() 整米高程的
#      尖点率 vs 同场 1/8 米量化 (= 修法 elev->1/8米 的纯试台预测)。
import numpy as np, struct, os, glob, sys

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
SEEDHEX = 'fa21cf3b2db81b9'
N = 2048 * 2048; SENT = -32768

def read_any(path):
    hlen = os.path.getsize(path) - 8 * N
    if hlen < 77 or hlen > 160: raise IOError('头长异常%d: %s' % (hlen, path))
    with open(path, 'rb') as f:
        h = f.read(hlen)
        f.seek(hlen);       elev = np.fromfile(f, '>i2', N).reshape(2048, 2048)
        f.seek(hlen + 4*N); mask = np.fromfile(f, np.uint8, N).reshape(2048, 2048)
        f.seek(hlen + 5*N); ws   = np.fromfile(f, '>i2', N).reshape(2048, 2048)
    return dict(fmt=struct.unpack('>i', h[4:8])[0], algo=struct.unpack('>i', h[8:12])[0], hlen=hlen), elev, mask, ws

def col_runs(wet, j):
    idx = np.nonzero(wet[:, j])[0]
    if idx.size == 0: return []
    brk = np.nonzero(np.diff(idx) > 1)[0]
    return [(int(s[0]), int(s[-1])) for s in np.split(idx, brk + 1)]

def multi_start(core_runs):
    # realdisk v5 原样: 每列最宽芯带为种, 双向走, 漂移阈 max(30, 0.6x带宽)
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

def edge_from_runs(trace, runs):
    # 沿迹逐列取重叠最大 run 的 (top,bot); 无则 None
    out = []
    for (j, cs, ce) in trace:
        bb, bov = None, 0
        for (s2, e2) in runs[j]:
            ov = min(ce, e2) - max(cs, s2) + 1
            if ov > bov: bov, bb = ov, (s2, e2)
        out.append(bb)
    return out

def cusps(bank):
    # |d2|>=3 尖点; NaN 邻域自动失效 (NaN>=3 为 False)
    bank = np.asarray(bank, float)
    if bank.size < 3: return np.array([], int)
    d2 = np.abs(np.diff(np.diff(bank)))
    return np.nonzero(np.isfinite(d2) & (d2 >= 3))[0]

def union_positions(banks, jj):
    pos = set()
    for b in banks:
        for i in cusps(b):
            pos.add(int(jj[min(int(i) + 2, len(jj) - 1)]))
    return sorted(pos)

tl = sorted(glob.glob(os.path.join(CACHE, 'v31', 'tile-2048-halo-128', 'seed-' + SEEDHEX, '**', '*.tdh'), recursive=True))
if not tl: print('v31 无 tile'); sys.exit(1)
target = next((p for p in tl if os.path.basename(p) == '-1_2.tdh'), tl[0])
hdr, elev, mask, ws = read_any(target)
print('靶 %s fmt=%d algo=%d 头=%dB' % (os.path.basename(target), hdr['fmt'], hdr['algo'], hdr['hlen']))

stamped = ws != SENT
wsm = np.where(stamped, ws, 0).astype(np.float64) / 8.0
water = stamped & (wsm > elev + 0.5)
core = stamped & (mask >= 140)

# 迹: 原向/转置双向试跑取最长 (v5 同款)
best = None
for nm, T in [('原', False), ('转置', True)]:
    E = elev.T if T else elev;   W = wsm.T if T else wsm
    WA = water.T if T else water; CO = core.T if T else core
    ST = stamped.T if T else stamped; MK = (mask.T if T else mask) > 0
    cruns = [col_runs(CO, j) for j in range(2048)]
    trs = multi_start(cruns); trs.sort(key=len, reverse=True)
    if trs and (best is None or len(trs[0]) > len(best['trace'])):
        best = dict(nm=nm, E=E, W=W, WA=WA, ST=ST, MK=MK, trace=trs[0])
print('胜出[%s] 迹长%d 列[%d,%d]' % (best['nm'], len(best['trace']), best['trace'][0][0], best['trace'][-1][0]))
if len(best['trace']) < 120: print('迹过短'); sys.exit(1)
trace = best['trace']; E = best['E']; W = best['W']; WA = best['WA']

# water 边最长连续段 (v5 同款)
wruns = [col_runs(WA, j) for j in range(2048)]
wrec = edge_from_runs(trace, wruns)
seg, i = (0, 0), 0
while i < len(wrec):
    if wrec[i] is None: i += 1; continue
    k = i
    while k < len(wrec) and wrec[k] is not None: k += 1
    if k - i > seg[1] - seg[0]: seg = (i, k)
    i = k
i0, i1 = seg; n = i1 - i0
if n < 100: print('水段过短 %d' % n); sys.exit(1)
jj   = np.array([trace[k][0] for k in range(i0, i1)], int)
top  = np.array([wrec[k][0] for k in range(i0, i1)], int)
bot  = np.array([wrec[k][1] for k in range(i0, i1)], int)
midc = np.array([(trace[k][1] + trace[k][2]) / 2.0 for k in range(i0, i1)])
print('水段 %d 列 列[%d,%d] 河宽中位%d' % (n, jj[0], jj[-1], int(np.median(bot - top + 1))))

# [E1] footprint 边: stamped 与 mask>0 两口径
for tag, M in [('stamped', best['ST']), ('mask>0', best['MK'])]:
    runs = [col_runs(M, j) for j in range(2048)]
    rec = edge_from_runs(trace, runs)[i0:i1]
    miss = sum(1 for r in rec if r is None)
    tA = np.array([r[0] if r else np.nan for r in rec], float)
    bA = np.array([r[1] if r else np.nan for r in rec], float)
    pA = union_positions([tA, bA], jj)
    print('[E1:%s] footprint 边: 顶%d 底%d 并集%d (缺口列%d)' % (tag, len(cusps(tA)), len(cusps(bA)), len(pA), miss))

# [E2] water 边 (v5 口径复现)
ct, cb = cusps(top), cusps(bot)
pos = union_positions([top, bot], jj)
sp = np.diff(pos) if len(pos) >= 2 else np.array([0])
u, c = np.unique(np.diff(top), return_counts=True)
print('[E2] water 边: 顶%d 底%d 并集%d (v5校准=137) 间距: 中位%.0f P10 %.0f P90 %.0f 最小%d 最大%d' %
      (len(ct), len(cb), len(pos), float(np.median(sp)), float(np.percentile(sp, 10)),
       float(np.percentile(sp, 90)), int(sp.min()), int(sp.max())))
print('     顶岸位移直方图 (v5签名 0x854/-1x702/-2x85/-3x20): ' + ' '.join('%dx%d' % (a, b) for a, b in zip(u, c)))

# [E3] 尖点三特征归因: elev整米步进 / 岸水位1/8米步进 / 航向二阶变化
le_t = E[np.maximum(top - 1, 0), jj].astype(float)      # 顶岸上第一干列高程(整米)
le_b = E[np.minimum(bot + 1, 2047), jj].astype(float)   # 底岸下第一干列高程
lws_t = W[top, jj]; lws_b = W[bot, jj]                   # 岸水列水位(米, 1/8米格)
f_et = np.abs(np.diff(le_t));  f_eb = np.abs(np.diff(le_b))
f_wt = np.abs(np.diff(lws_t)); f_wb = np.abs(np.diff(lws_b))
f_c = np.abs(np.diff(np.diff(midc)))
cpos = np.array(sorted({int(i) for i in ct} | {int(i) for i in cb}), int)
dense_of = {}
if cpos.size:
    cps = cpos + 2
    for a in range(len(cps)):
        g = []
        if a > 0: g.append(cps[a] - cps[a-1])
        if a < len(cps) - 1: g.append(cps[a+1] - cps[a])
        dense_of[int(cpos[a])] = (min(g) <= 5) if g else True
def rates(cidx, fe, fw, tag):
    if len(cidx) == 0: print('  %s: 无尖点' % tag); return
    fev = np.array([max(fe[i], fe[i+1]) for i in cidx])
    fwv = np.array([max(fw[i], fw[i+1]) for i in cidx])
    fcv = np.array([f_c[i] if i < len(f_c) else 0.0 for i in cidx])
    none3 = float(np.mean((fev < 1.0) & (fwv < 0.12) & (fcv < 1.0)))
    print('  %s n=%d: elev步进率 %.2f (基线 %.2f, %.1fx) | ws步进率 %.2f (基线 %.2f) | 航向变化率 %.2f (基线 %.2f) | 三皆无 %.2f' %
          (tag, len(cidx), float(np.mean(fev >= 1)), float(np.mean(fe >= 1)),
           float(np.mean(fev >= 1)) / max(float(np.mean(fe >= 1)), 1e-9),
           float(np.mean(fwv >= 0.12)), float(np.mean(fw >= 0.12)),
           float(np.mean(fcv >= 1)), float(np.mean(f_c >= 1)), none3))
    dd = [i for i in cidx if dense_of.get(int(i), True)]
    ds = [i for i in cidx if not dense_of.get(int(i), True)]
    if dd and ds:
        fed = np.array([max(fe[i], fe[i+1]) for i in dd]); fds = np.array([max(fe[i], fe[i+1]) for i in ds])
        fwd = np.array([max(fw[i], fw[i+1]) for i in dd]); fws = np.array([max(fw[i], fw[i+1]) for i in ds])
        print('    密集层(近邻<=5) n=%d: elev步进率 %.2f ws步进率 %.2f | 稀疏尾 n=%d: elev步进率 %.2f ws步进率 %.2f' %
              (len(dd), float(np.mean(fed >= 1)), float(np.mean(fwd >= 0.12)),
               len(ds), float(np.mean(fds >= 1)), float(np.mean(fws >= 0.12))))
print('[E3] 三特征归因 (elev步进=岸上高程整米跳变; ws步进=岸水位1/8米跳变; 航向=迹中点|d2|>=1):')
rates(ct, f_et, f_wt, '顶岸')
rates(cb, f_eb, f_wb, '底岸')

# [E4] 合成交叉充分性: 真横坡+水位趋势+直线课程, 唯一变量=高程量化粒度
s_r = float(np.median((E[np.minimum(top + 3, 2047), jj] - E[np.maximum(top - 3, 0), jj]) / 6.0))
kc = np.arange(n, dtype=float)
pf = np.polyfit(kc, midc, 1); tstar = pf[0] * kc + pf[1]
pl = np.polyfit(kc, lws_t, 1); Lline = pl[0] * kc + pl[1]
W2 = int(np.median(bot - top) // 2) + 2
topq = np.full(n, np.nan); topq8 = np.full(n, np.nan)
for k in range(n):
    lo = int(max(0, np.floor(tstar[k] - W2))); hi = int(min(2047, np.ceil(tstar[k] + W2)))
    rr = np.arange(lo, hi + 1, dtype=float)
    land = s_r * (rr - tstar[k]) + (Lline[k] - 0.5)     # 平滑地, 锚定平滑交叉在带心
    wet  = Lline[k] > np.round(land) + 0.5              # 整米量化 (现状)
    wet8 = Lline[k] > np.round(land * 8.0) / 8.0 + 0.5  # 1/8米量化 (修后)
    if wet.any():  topq[k]  = rr[np.nonzero(wet)[0][0]]
    if wet8.any(): topq8[k] = rr[np.nonzero(wet8)[0][0]]
cq, cq8 = cusps(topq), cusps(topq8)
print('[E4] 合成交叉 (横坡 %.3f m/列, 水位趋势 %+.4f m/列, 带半宽 %d):' % (s_r, pl[0], W2))
print('     整米 elev: %d 尖点/%d 列 (%.1f%%) | 1/8米 elev: %d (%.1f%%) | 真实water边率 %.1f%%' %
      (len(cq), n, 100.0 * len(cq) / n, len(cq8), 100.0 * len(cq8) / n, 100.0 * len(pos) / n))