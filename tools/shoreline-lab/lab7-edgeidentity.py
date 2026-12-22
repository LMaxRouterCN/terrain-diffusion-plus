# -*- coding: utf-8 -*-
# lab7-edgeidentity.py (2026-12-13): E1悖论解剖 — stamped/water/mask>0 三边身份 + 拾取伪影 + 足印几何分层
# 背景: lab6 E1:stamped=137=E2:water (逐岸70/68全同) 但 mask>0=33; lab 浮点场足印边 0 尖点;
#   updateChannelCell 已读: ws 对一切 section>0 格无条件写入(无 elev 耦合) -> stamped=纯盖章足印。
# 候选: (a) water≡stamped±镶边(河灌满显示足印; 尖点住足印包络, 汇流半径跳变解释±24/±47/±115大跳)
#       (b) 拾取伪影(多 run 列换轨=假尖点; mask>0 run 稀疏->33) (c) mask 语义≠prof×255。
# 测: 1三边逐列身份+带内stamped∧¬water 2三边尖点位置交集 3无歧义列复计+elev/ws步进特征
#     4大跳(|d1|>=4)vs小尖分层 5视觉缺口列 x=3725 对位 + 本盘 top3 缺口世界 x。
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

tl = sorted(glob.glob(os.path.join(CACHE, 'v31', 'tile-2048-halo-128', 'seed-' + SEEDHEX, '**', '*.tdh'), recursive=True))
target = next((p for p in tl if os.path.basename(p) == '-1_2.tdh'), tl[0])
tail5, elev, mask, ws = read_any(target)
oi, oj = tail5[0], tail5[1]
stamped = ws != SENT
wsm = np.where(stamped, ws, 0).astype(np.float64) / 8.0
water = stamped & (wsm > elev + 0.5)
core  = stamped & (mask >= 140)
mkpos = mask > 0

cruns = [col_runs(core, j) for j in range(2048)]
trs = multi_start(cruns); trs.sort(key=len, reverse=True)
trace = trs[0]
print('靶 %s 迹长%d 列[%d,%d] origin z=%d x=%d (世界x=oj+jj)' %
      (os.path.basename(target), len(trace), trace[0][0], trace[-1][0], oi, oj))
wruns = [col_runs(water,   j) for j in range(2048)]
sruns = [col_runs(stamped, j) for j in range(2048)]
mruns = [col_runs(mkpos,   j) for j in range(2048)]

def pick(runs):
    out = []
    for (j, cs, ce) in trace:
        bb, bov = None, 0
        for (s2, e2) in runs[j]:
            ov = min(ce, e2) - max(cs, s2) + 1
            if ov > bov: bov, bb = ov, (s2, e2)
        out.append(bb)
    return out

wp, sp, mp = pick(wruns), pick(sruns), pick(mruns)
i = 0; seg = (0, 0)
while i < len(wp):
    if wp[i] is None: i += 1; continue
    k = i
    while k < len(wp) and wp[k] is not None: k += 1
    if k - i > seg[1] - seg[0]: seg = (i, k)
    i = k
i0, i1 = seg; n = i1 - i0
jj = np.array([trace[k][0] for k in range(i0, i1)])
def banks(p):
    return (np.array([p[k][0] if p[k] else np.nan for k in range(i0, i1)], float),
            np.array([p[k][1] if p[k] else np.nan for k in range(i0, i1)], float))
tw, bw = banks(wp); ts, bs = banks(sp); tm, bm = banks(mp)
print('水段 %d 列 列[%d,%d] 河宽中位%d' % (n, jj[0], jj[-1], int(np.median(bw - tw + 1))))

# 1 三边逐列身份 + 带内非水足印格
for nm, T, B in [('stamped', ts, bs), ('mask>0', tm, bm)]:
    print('[身份 water vs %-8s] 顶同列 %d/%d 底同列 %d/%d 最大偏差 顶%.0fpx 底%.0fpx' %
          (nm, int(np.sum(T == tw)), n, int(np.sum(B == bw)), n,
           float(np.nanmax(np.abs(T - tw))), float(np.nanmax(np.abs(B - bw)))))
r0 = int(np.nanmin(ts)) - 5; r1 = int(np.nanmax(bs)) + 6
sub = slice(int(jj[0]), int(jj[-1]) + 1)
extra = int((stamped[r0:r1, sub] & ~water[r0:r1, sub]).sum())
print('[镶边] 带内 stamped∧¬water = %d 格 (水灌满足印则≈0)' % extra)

# 2 三边尖点位置交集
def cusps(b):
    d2 = np.abs(np.diff(np.diff(np.asarray(b, float))))
    return np.nonzero(np.isfinite(d2) & (d2 >= 3))[0]
ctw, cbw = cusps(tw), cusps(bw)
cts, cbs = cusps(ts), cusps(bs)
ctm, cbm = cusps(tm), cusps(bm)
def pos(c): return set(int(jj[min(int(i) + 2, n - 1)]) for i in c)
PWt, PBt = pos(ctw), pos(cbw)
PSt, PSb = pos(cts), pos(cbs)
PMt, PMb = pos(ctm), pos(cbm)
PW, PS, PM = PWt | PBt, PSt | PSb, PMt | PMb
print('[尖点数] water 顶%d底%d | stamped 顶%d底%d | mask 顶%d底%d' %
      (len(ctw), len(cbw), len(cts), len(cbs), len(ctm), len(cbm)))
print('[位置交集] water∩stamped %d / 并 %d (%.0f%% 同列) | water∩mask %d' %
      (len(PW & PS), len(PW | PS), 100.0 * len(PW & PS) / max(len(PW | PS), 1), len(PW & PM)))

# 3 无歧义列复计 (该列 stamped 与 water 各恰一条 run)
una = np.array([len(sruns[int(j)]) == 1 and len(wruns[int(j)]) == 1 for j in jj])
def cusp_in_una(c):
    return [int(i) for i in c if i + 3 <= n and una[i:i+3].all()]
uc_t, uc_b = cusp_in_una(ctw), cusp_in_una(cbw)
win = int(una.sum())
print('[无歧义] %d/%d 列单 run; 其中 water 尖点 顶%d 底%d (率 %.1f%% vs 全段 %.1f%%)' %
      (win, n, len(uc_t), len(uc_b), 100.0 * (len(uc_t) + len(uc_b)) / max(win, 1),
       100.0 * (len(ctw) + len(cbw)) / n))
le_t = elev[np.maximum(tw - 1, 0).astype(int), jj].astype(float)
lw_t = wsm[tw.astype(int), jj]
fe = np.abs(np.diff(le_t)); fw = np.abs(np.diff(lw_t))
def feat(uc):
    if not uc: return '无'
    e = np.array([max(fe[i], fe[i+1]) for i in uc]); w = np.array([max(fw[i], fw[i+1]) for i in uc])
    return 'n=%d elev步进率%.2f ws步进率%.2f' % (len(uc), float(np.mean(e >= 1)), float(np.mean(w >= 0.12)))
print('[无歧义尖点特征] 顶岸: %s | 底岸: %s' % (feat(uc_t), feat(uc_b)))

# 4 大跳 vs 小尖分层
d1t, d1b = np.diff(tw), np.diff(bw)
def split_big(c, d1):
    if not len(c): return '无'
    j = np.array([max(abs(d1[min(int(i)+1, len(d1)-1)]), abs(d1[min(int(i)+2, len(d1)-1)])) for i in c])
    return '大(|d1|>=4)%d 小%d' % (int((j >= 4).sum()), int((j < 4).sum()))
print('[大小分层] water顶: %s | water底: %s | stamped顶: %s' %
      (split_big(ctw, d1t), split_big(cbw, d1b), split_big(cts, np.diff(ts))))

# 5 世界坐标对位
allpos = sorted(PW)
if len(allpos) >= 4:
    gaps = sorted(((allpos[k+1] - allpos[k], allpos[k]) for k in range(len(allpos)-1)), reverse=True)[:3]
    print('[本盘 top3 缺口] ' + ' | '.join('x=%d 后间隔%d列' % (oj + g[0], g[1]) for g in gaps))
for x in (3725,):
    col = x - oj
    hit = np.nonzero(jj == col)[0]
    if hit.size:
        k = int(hit[0])
        print('[对位 x=%d] 列%d: stamped runs=%d water runs=%d 无歧义=%s 尖点=%s' %
              (x, col, len(sruns[col]), len(wruns[col]), bool(una[k]), col in PW))
    else:
        print('[对位 x=%d] 列%d 不在段[%d,%d] (oj=%d, 段世界x[%d,%d])' %
              (x, col, jj[0], jj[-1], oj, oj + jj[0], oj + jj[-1]))