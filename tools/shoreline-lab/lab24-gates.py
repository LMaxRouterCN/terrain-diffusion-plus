# -*- coding: utf-8 -*-
# lab24-gates.py (2026-12-14): v32 真盘上复刻 reshapeOneConfluence 门控, 判 11 个 FUSED 站为何无一生效
# 方法: 主迹+贴岸带检测(lab15机器) -> 带脊线(每列带run中心)作支流脊线代理 ->
#   d[k]=脊点到主迹宿窗(站列±100)的最小距离 -> 中值滤波(窗7) -> delta0/sStar/平台检验 -> 四道门逐站判决
# 假设: 融合端(最近站列的带端)=河口端; 若 d 剖面反向则自动翻转。
# 局限(诚实): 带寿命=K下界(真链可向上游延伸, K<30 不等于代码必拒); 脊线代理噪声±1-2格;
#   宿窗±100列为代码80上+40下的超集; 融合区主run被带水加宽会平移宿脊几格(仅影响小k)。
import numpy as np, struct, os, glob

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
N = 2048 * 2048; SENT = -32768
OJ, OI = 3584, -2560
# lab22 FUSED 站 (x, jump_v32): c = x - OJ
SITES = [(5047,47),(5042,38),(4471,24),(5030,23),(5439,17),(5380,16),(5137,14),(4990,14),(3819,12),(4484,9),(5426,9)]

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

def multi_start(core_runs):  # 同 lab15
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

files = [p for p in glob.glob(os.path.join(CACHE, '**', '*.tdh'), recursive=True) if (os.sep + 'v32' + os.sep) in p]
target = next(p for p in files if os.path.basename(p) == '-1_2.tdh')
tail5, elev, mask, ws = read_any(target)
stamped = ws != SENT
wsm = np.where(stamped, ws, 0).astype(np.float64) / 8.0
water = stamped & (wsm > elev + 0.5)
corem = stamped & (mask >= 140)
cruns = [col_runs(corem, j) for j in range(2048)]
trs = multi_start(cruns); trs.sort(key=len, reverse=True)
trace = trs[0]
wruns = [col_runs(water, j) for j in range(2048)]
# 主迹 = 最长连续有水段(同lab15取法)
best, cur = [], []
for (j, cs, ce) in trace:
    r, bov = None, 0
    for (s2, e2) in wruns[j]:
        ov = min(ce, e2) - max(cs, s2) + 1
        if ov > bov: bov, r = ov, (s2, e2)
    if r is None:
        if len(cur) > len(best): best = cur
        cur = []
    else:
        cur.append((j, r))
if len(cur) > len(best): best = cur
jj = [p[0] for p in best]
tw = np.array([p[1][0] for p in best], float)
bw = np.array([p[1][1] for p in best], float)
kcol = {j: k for k, j in enumerate(jj)}
print('[0] 主迹长 %d 列 x[%d..%d]' % (len(jj), jj[0]+OJ, jj[-1]+OJ))

for (x, jump) in SITES:
    c = x - OJ
    if c not in kcol:
        c = min(jj, key=lambda j: abs(j - c))
    k0 = kcol[c]
    host = np.array([(0.5*(tw[k]+bw[k]), float(jj[k]))
                     for k in range(max(0, k0-100), min(len(jj), k0+101))])
    # 贴岸带收集: 列 k0-70..k0+8, 主run两侧 gap<=20 的非主 run
    bands = {'T': {}, 'B': {}}
    for k in range(max(0, k0-70), min(len(jj), k0+9)):
        j = jj[k]; mt, mb = int(tw[k]), int(bw[k])
        for (s2, e2) in wruns[j]:
            if (s2, e2) == (mt, mb): continue
            gt = mt - e2 - 1 if e2 < mt else -1
            gb = s2 - mb - 1 if s2 > mb else -1
            side = 'T' if 0 <= gt <= 20 else ('B' if 0 <= gb <= 20 else None)
            if side: bands[side][j] = (0.5*(s2+e2), float(j), e2-s2+1)
    printed = False
    for side in ('T', 'B'):
        cols = sorted(bands[side])
        if len(cols) < 3: continue
        groups, g = [], [cols[0]]
        for a, b in zip(cols, cols[1:]):
            if b - a <= 3: g.append(b)
            else: groups.append(g); g = [b]
        groups.append(g)
        gg = max(groups, key=lambda G: G[-1])
        x1 = gg[-1]
        if c - x1 > 14 or x1 > c + 2: continue  # 不在本站前融合
        printed = True
        spine = [bands[side][j] for j in gg]  # 列升序
        dAll = [float(np.min(np.hypot(host[:,0]-p[0], host[:,1]-p[1]))) for p in spine]
        # 河口端 = 前5点平均d较小的一端; 翻转成 河口->上游
        if np.mean(dAll[-5:]) < np.mean(dAll[:5]):
            spine = spine[::-1]; dAll = dAll[::-1]
        K = len(spine) - 1
        ds = [float(np.median(dAll[max(0, i-3):min(len(dAll), i+4)])) for i in range(len(dAll))]
        seg = ds[15:min(K, 60)+1] if len(ds) > 15 else ds
        delta0 = float(np.median(seg))
        sStar = next((i for i, v in enumerate(ds) if v >= 0.85*delta0), -1)
        if sStar >= 0:
            plat = float(np.median(ds[min(len(ds)-1, sStar+6):min(len(ds), sStar+19)]))
        else:
            plat = -1.0
        gK = 'PASS' if K >= 30 else 'FAIL/不确定(K=%d<30, 带短但真链可延伸)' % K
        if sStar < 0: gS = 'FAIL(未达0.85*delta0)'
        elif sStar > 10: gS = 'FAIL(sStar=%d>10 斜入)' % sStar
        else: gS = 'PASS(%d)' % sStar
        gP = 'PASS' if plat >= 0.8*delta0 else 'FAIL(平台%.1f<%.1f)' % (plat, 0.8*delta0)
        fire = (K >= 30 and 0 <= sStar <= 10 and plat >= 0.8*delta0)
        print('x=%d jump=%-2d %s带: 寿%d列 x[%d..%d] delta0=%.1f 斜坡预算=%.0f列 | K门:%s sStar门:%s 平台门:%s => %s' % (
            x, jump, side, len(gg), gg[0]+OJ, x1+OJ, delta0, 1.73*delta0, gK, gS, gP,
            '会触发(但栅格没变=>概念死)' if fire else '被拒(门控bug, 可修)'))
    if not printed:
        print('x=%d jump=%d : 站前未检到贴岸带(带检测tolerance内)' % (x, jump))