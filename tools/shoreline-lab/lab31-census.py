# -*- coding: utf-8 -*-
# lab31-census.py — 括号定量v2. lab30的单run行判据失败(全盘仅21行合格): 主河在本窗口
# 与支流/湖沼连通成10万格巨域, 大多数行有多个水run. 改用: 连通域内每行取宽90..400的
# 最宽run为主run, 中心列连续性门(相邻行中心差<=60格)防跳湖跳汇口, 断链处切段.
# 测量: [1]岸线直段谱(长度/斜率分布, D8整数斜率族命中率)
#      [2]段间夹角 — 验证max的"30度扇形"
#      [3]角点圆化度 = 交点附近实测边到两段折线的最大偏距(尖角->小, 已圆化->大)
# 对照: v29(三自由度前) vs v32(修复前) vs v34(中心线样条平滑ccs3.5, 现役). L/R=左右岸, M=中心线.
import struct, re, math
from collections import Counter

CACHE = r"E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30"
SEG = r"\tile-2048-halo-128\seed-fa21cf3b2db81b9\scale-6\sources-unrestricted\k30.0\g5.0"
V29 = CACHE + r"\v29" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8\-1_2.tdh"
V32 = CACHE + r"\v32" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8-m24.0-0.4-wm0.15-7.0-bo0.08-2.5-bi0.05-6.0\-1_2.tdh"
V34 = CACHE + r"\v34" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8-m24.0-0.4-wm0.15-7.0-bo0.08-2.5-bi0.05-6.0-ts1.0-ccs3.5\-1_2.tdh"   # 段名经lab33普查实证(轮272)
SIZE = 2048; N = SIZE * SIZE
OI, OJ = -2560, 3584          # 本tile z/x原点(块坐标)
TI, TJ = 948, 203              # max位置: z-1612, x3787
Z0, Z1 = TI - 400, TI + 400    # 普查窗口 z-2012..-1212
RUN1 = re.compile(b'\x01+')
FAM = [0.0, 1/3., 0.5, 2/3., 1.0, 1.5, 2.0, 2.5, 3.0, 4.0]   # D8整数斜率族 |dx/dz|

def read_mask(path):
    with open(path, 'rb') as f:
        h = f.read(12)
        fmt, = struct.unpack('>i', h[4:8])
        headlen = 117 if fmt >= 10 else (113 if fmt >= 9 else (109 if fmt >= 8 else 77))   # 头长: fmt>=10=117B(v34,+1float ccs), fmt>=9=113B, fmt>=8=109B, else=77B
        f.seek(headlen + 4 * N)                # 跳elev(2N)+biomes(2N)到mask
        return f.read(N)

def build(b):
    # 4连通域标注(并查集) + 就近选含max位置的连通域(lab30同款, 防远处大湖抢位)
    parent = []
    def find(x):
        r = x
        while parent[r] != r: r = parent[r]
        while parent[x] != r: parent[x], x = r, parent[x]
        return r
    prev = []; allruns = []
    for i in range(SIZE):
        base = i * SIZE; cur = []
        for m in RUN1.finditer(b[base:base + SIZE]):
            s, e = m.start(), m.end()
            labs = [pl for (ps, pe, pl) in prev if ps < e and s < pe]
            if labs:
                rt = find(labs[0])
                for L in labs[1:]:
                    rL = find(L)
                    if rL != rt: parent[rL] = rt
                lbl = rt
            else:
                parent.append(len(parent)); lbl = len(parent) - 1
            cur.append((s, e, lbl)); allruns.append((i, s, e, lbl))
        prev = cur
    cand = []
    for (i, s, e, lbl) in allruns:
        rd = abs(i - TI)
        if rd > 150: continue
        d = (TJ - e) if e <= TJ else ((s - TJ) if s >= TJ else 0)
        if d > 80: continue
        cand.append((rd * 3 + d, lbl))
    cand.sort()
    root = find(cand[0][1])
    rows = {}
    for (i, s, e, lbl) in allruns:
        if find(lbl) == root: rows.setdefault(i, []).append((s, e))
    return rows

def trace(rows):
    # 主run追踪: 每行宽90..400最宽run, 中心列连续门±60格
    chain = {}; last_c = None
    for i in sorted(rows):
        if not (Z0 <= i <= Z1): continue
        cands = [(s, e) for (s, e) in rows[i] if 90 <= e - s <= 400]
        if not cands: last_c = None; continue
        s, e = max(cands, key=lambda r: r[1] - r[0])
        c = (s + e) / 2.0
        if last_c is not None and abs(c - last_c) > 60:
            last_c = None; continue
        chain[i] = (s, e - 1); last_c = c
    return chain

def segments(ks, seq, minlen=6, tol=0.15, W=9):
    # 窗口回归斜率 -> 连续同斜率段(长>=minlen)
    n = len(ks)
    if n < 20: return []
    sl = []
    for k in range(n):
        a = max(0, k - W // 2); b = min(n - 1, k + W // 2)
        zz = ks[a:b + 1]; yy = seq[a:b + 1]
        mz = sum(zz) / len(zz); my = sum(yy) / len(yy)
        sxy = sum((z - mz) * (y - my) for z, y in zip(zz, yy))
        szz = sum((z - mz) ** 2 for z in zz)
        sl.append(sxy / szz if szz else 0.0)
    segs = []; i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(sl[j + 1] - sl[i]) <= tol: j += 1
        if j - i + 1 >= minlen:
            zz = ks[i:j + 1]; yy = seq[i:j + 1]
            mz = sum(zz) / len(zz); my = sum(yy) / len(yy)
            sxy = sum((z - mz) * (y - my) for z, y in zip(zz, yy))
            szz = sum((z - mz) ** 2 for z in zz)
            segs.append((i, j, sxy / szz if szz else 0.0))
        i = j + 1
    return segs

def corners(ks, seq, segs):
    # 相邻段夹角 + 角点圆化度(交点±7行内实测边到两段直线的最小距离的最大值)
    res = []
    for a in range(len(segs) - 1):
        i1, j1, s1 = segs[a]; i2, j2, s2 = segs[a + 1]
        if i2 - j1 > 30: continue          # 段间空档太远不算同一拐角
        if abs(s1 - s2) < 0.08: continue
        z1, y1 = ks[j1], seq[j1]; z2, y2 = ks[i2], seq[i2]
        ang = math.degrees(math.atan(s2) - math.atan(s1))
        if abs(ang) < 8: continue
        n1 = math.sqrt(1 + s1 * s1); n2 = math.sqrt(1 + s2 * s2)
        bulge = 0.0
        for k in range(max(0, j1 - 7), min(len(ks), j2 + 8)):
            z, y = ks[k], seq[k]
            d1 = abs(y - (y1 + s1 * (z - z1))) / n1
            d2 = abs(y - (y2 + s2 * (z - z2))) / n2
            bulge = max(bulge, min(d1, d2))
        res.append((round(ang, 1), round(bulge, 1), j1 - i1 + 1, j2 - i2 + 1))
    return res

tbl = bytes(1 if v >= 140 else 0 for v in range(256))
for tag, path in (('v29', V29), ('v32', V32), ('v34', V34)):   # v34=修复后对照(轮274接入)
    mask = read_mask(path)
    rows = build(mask.translate(tbl))
    chain = trace(rows)
    ks = sorted(chain)
    if not ks:
        print('=== %s: 追踪链空 ===' % tag); continue
    parts = []; cur = [ks[0]]
    for k in ks[1:]:
        if k - cur[-1] > 5: parts.append(cur); cur = [k]
        else: cur.append(k)
    parts.append(cur)
    parts = [p for p in parts if len(p) >= 40]
    print('=== %s: 追踪链 %d行 -> 断链切分后有效段链%d条(各行数 %s) ===' % (
        tag, len(ks), len(parts), [len(p) for p in parts]))
    agg = {nm: {'seg': [], 'cor': [], 'diff': Counter()} for nm in ('L', 'R', 'M')}
    for p in parts:
        for nm in ('L', 'R', 'M'):
            if nm == 'L': seq = [chain[k][0] for k in p]
            elif nm == 'R': seq = [chain[k][1] for k in p]
            else: seq = [(chain[k][0] + chain[k][1]) / 2.0 for k in p]
            segs = segments(p, seq)
            agg[nm]['seg'] += segs
            agg[nm]['cor'] += corners(p, seq, segs)
            if nm in ('L', 'R'):
                for t in range(len(p) - 1):
                    if p[t + 1] - p[t] == 1:
                        agg[nm]['diff'][round(seq[t + 1] - seq[t])] += 1
    for nm in ('L', 'R', 'M'):
        A = agg[nm]
        if not A['seg']: continue
        lens = sorted(j - i + 1 for (i, j, s) in A['seg'])
        famhit = sum(1 for (i, j, s) in A['seg'] if min(abs(abs(s) - f) for f in FAM) <= 0.08)
        tops = sorted(A['seg'], key=lambda t: -(t[1] - t[0]))[:6]
        print('  [%s] 直段=%d: 长p50=%d p90=%d max=%d | D8族命中%d/%d' % (
            nm, len(lens), lens[len(lens)//2], lens[int(0.9*(len(lens)-1))], lens[-1], famhit, len(lens)))
        print('    最长6段(斜率x行数): %s' % ' '.join('%.2fx%d' % (s, j - i + 1) for (i, j, s) in tops))
        if nm != 'M':
            print('    块级差分top6: %s' % sorted(A['diff'].items(), key=lambda kv: -kv[1])[:6])
        if A['cor']:
            angs = sorted(abs(c[0]) for c in A['cor'])
            bl = sorted(c[1] for c in A['cor'])
            print('    拐角%d个: 角p50=%.0f° 范围%.0f..%.0f | 圆化凸度p50=%.1f p90=%.1f max=%.1f格' % (
                len(angs), angs[len(angs)//2], angs[0], angs[-1],
                bl[len(bl)//2], bl[int(0.9*(len(bl)-1))], bl[-1]))
            print('    拐角明细(角°,凸度格,前段行,后段行): %s' % A['cor'][:10])
    print()