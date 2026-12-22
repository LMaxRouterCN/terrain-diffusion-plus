# -*- coding: utf-8 -*-
# lab30-eyes.py — 亲眼查括号: 按max位置锁定主河连通域 + 视点窗口ASCII渲染 + 括号普查
# 前情(lab29): 贴岸带仅占主河5.3% -> 择主=主河本体岸线; v31与v32水面统计完全一致(C2本tile零操作);
#              三自由度动了岸线直方图但整数斜率结构未变 -> 杠杆A(±15%@7W~900格)波长比括号尺度慢一个数量级, 无效。
# 本lab回答: [1]主河连通域在哪(按max位置z-1612/x3787选, 不按最大面积防湖抢位) [2]视点段岸线长什么样(渲染)
#            [3]括号定量: 每个恒向曲率段的转角度数/半径/弧长 — 验证"30度扇形"与"半径约等于半宽"(机制v2判据)
#            [4]中心线滑窗斜率谱 — D8指纹应现为0/±0.5/±1/±2离散峰
import struct, re, math
from collections import Counter

CACHE = r"E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30"
SEG = r"\tile-2048-halo-128\seed-fa21cf3b2db81b9\scale-6\sources-unrestricted\k30.0\g5.0"
V29 = CACHE + r"\v29" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8\-1_2.tdh"
V32 = CACHE + r"\v32" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8-m24.0-0.4-wm0.15-7.0-bo0.08-2.5-bi0.05-6.0\-1_2.tdh"
SIZE = 2048; N = SIZE * SIZE
OI, OJ = -2560, 3584          # 本tile: z从-2560起, x从3584起
TI, TJ = 948, 203             # max位置: z-1612->行948, x3787->列203
RUN1 = re.compile(b'\x01+')

def read_mask(path):
    with open(path, 'rb') as f:
        h = f.read(12)
        fmt, = struct.unpack('>i', h[4:8])
        headlen = 117 if fmt >= 10 else (113 if fmt >= 9 else (109 if fmt >= 8 else 77))   # 头长: fmt>=10=117B(v34,+1float ccs), fmt>=9=113B, fmt>=8=109B, else=77B
        f.seek(headlen + 4 * N)             # 跳过elev(2N)+biomes(2N)到mask
        return fmt, f.read(N)

def label_runs(b):
    # 行程编码+并查集做4连通域标注; parent/findAll内路径压缩
    parent = []
    def find(x):
        r = x
        while parent[r] != r: r = parent[r]
        while parent[x] != r: parent[x], x = r, parent[x]
        return r
    prev = []; allruns = []
    for i in range(SIZE):
        base = i * SIZE
        cur = []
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
    return allruns, find

def comp_rows_of(allruns, find, root):
    rows = {}
    for (i, s, e, lbl) in allruns:
        if find(lbl) == root: rows.setdefault(i, []).append((s, e))
    return rows

def pick_target_component(allruns, find):
    # 在max位置附近找最近的水体run, 取其连通域(防远处大湖抢位)
    cand = []
    for (i, s, e, lbl) in allruns:
        rd = abs(i - TI)
        if rd > 150: continue
        if e <= TJ: d = TJ - e
        elif s >= TJ: d = s - TJ
        else: d = 0
        if d > 80: continue
        cand.append((rd * 3 + d, lbl))
    if not cand: return None
    cand.sort()
    return find(cand[0][1])

def med(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else 0

def census(tag, rows):
    # 括号普查: 可靠行=该行恰一个run且宽90..400(主河本体无旁水干扰)
    L = {}; R = {}
    for i, rs in rows.items():
        if len(rs) == 1:
            s, e = rs[0]
            if 90 <= e - s <= 400: L[i] = s; R[i] = e - 1
    ks = sorted(L)
    groups = []; g = []
    for i in ks:
        if g and i - g[-1] > 3: groups.append(g); g = []
        g.append(i)
    if g: groups.append(g)
    lens = [len(x) for x in groups]
    groups = [x for x in groups if len(x) >= 80]
    print('  [%s] 主河可靠行(单run宽90..400)=%d, 各组行数=%s, 取>=80行的组=%d个' % (tag, len(ks), lens, len(groups)))
    if not groups: return
    hw = med([R[i] - L[i] + 1 for i in ks]) / 2.0
    print('  [%s] 中位半宽=%.0f格' % (tag, hw))
    for bname, S in (('L', L), ('R', R)):
        brackets = []; straights = []
        for g in groups:
            n = len(g); vals = [S[i] for i in g]
            ang = [None] * n
            for k in range(6, n - 6):
                ang[k] = (vals[k + 6] - vals[k - 6]) / 12.0   # 滑窗斜率(12行窗)
            th = [None] * n
            for k in range(n - 1):
                if ang[k] is None or ang[k + 1] is None: continue
                d = math.degrees(math.atan2(ang[k + 1], 1.0)) - math.degrees(math.atan2(ang[k], 1.0))
                if d > 180: d -= 360
                if d < -180: d += 360
                th[k] = d                                    # 岸线方向每行转角(度)
            sm = []
            for k in range(n):
                w5 = [t for t in th[max(0, k - 2):k + 3] if t is not None]
                sm.append(sum(w5) / len(w5) if w5 else 0.0)   # 5行平滑转角
            k = 0
            while k < n:
                if abs(sm[k]) < 0.4:                          # 近零曲率=直段候选
                    j = k
                    while j < n and abs(sm[j]) < 0.4: j += 1
                    if j - k >= 12: straights.append(j - k)
                    k = j; continue
                sgn = 1 if sm[k] > 0 else -1
                j = k; acc = 0.0
                while j < n and ((sm[j] > 0) - (sm[j] < 0)) == sgn:  # 恒向曲率段=括号候选
                    if th[j] is not None: acc += th[j]
                    j += 1
                if abs(acc) >= 15.0:
                    brackets.append((j - k, acc, (j - k) * 57.2958 / abs(acc)))  # 半径=弧长/转角
                k = j
        bk = Counter(); tby = {}
        for (l, t, r) in brackets:
            key = 'A<20行' if l < 20 else ('B20-60行' if l <= 60 else ('C60-200行' if l <= 200 else 'D>200行'))
            bk[key] += 1; tby.setdefault(key, []).append((l, abs(t), r))
        print('  [%s %s岸] 恒向弯段(累计转角>=15°)分桶: %s' % (tag, bname, dict(bk) if bk else '无'))
        for key in ('A<20行', 'B20-60行', 'C60-200行', 'D>200行'):
            if not bk[key]: continue
            lst = tby[key]
            print('    %s: n=%d 转角p50=%d° 半径p50=%d格(半宽%.0f, 比=%.1f) 弧长p50=%d行' % (
                key, len(lst), med([t for l, t, r in lst]), med([r for l, t, r in lst]),
                hw, (med([r for l, t, r in lst]) / hw if hw else 0), med([l for l, t, r in lst])))
        if straights:
            print('  [%s %s岸] 直段(>=12行): n=%d 长p50=%d p90=%d' % (
                tag, bname, len(straights), med(straights),
                sorted(straights)[int(0.9 * (len(straights) - 1))] if len(straights) > 1 else 0))
    C = {i: (L[i] + R[i]) / 2.0 for i in L}
    hist = Counter()
    for g in groups:
        n = len(g); vals = [C[i] for i in g]
        for k in range(6, n - 6):
            hist[round((vals[k + 6] - vals[k - 6]) / 24.0 * 2) / 2.0] += 1
    print('  [%s] 中心线滑窗斜率谱(0.5步进, D8指纹应现0/±0.5/±1/±2峰): %s' % (
        tag, sorted(hist.items(), key=lambda kv: -kv[1])[:10]))

def render(mask, i0, i1, j0, j1, si=2, sj=2):
    print('    x: %d..%d(每字符%d格) | #=水面(掩码>=140) .=湿足印(0<v<140) 空=陆地 | >>行=z-1612(你的位置)' % (OJ + j0, OJ + j1, sj))
    for ci in range(i0, i1, si):
        chars = []
        for cj in range(j0, j1, sj):
            mx = 0
            for di in range(si):
                ii = ci + di
                if ii >= SIZE: continue
                base = ii * SIZE
                for dj in range(sj):
                    jj = cj + dj
                    if jj >= SIZE: continue
                    v = mask[base + jj]
                    if v >= 140: mx = 2; break
                    elif v > 0 and mx == 0: mx = 1
                if mx == 2: break
            chars.append('#' if mx == 2 else ('.' if mx == 1 else ' '))
        mark = '>>' if ci <= TI < ci + si else '  '
        print('%s%6d %s' % (mark, OI + ci, ''.join(chars)))

tbl = bytes(1 if v >= 140 else 0 for v in range(256))
comps = {}
for tag, path in (('v29', V29), ('v32', V32)):
    fmt, mask = read_mask(path)
    b = mask.translate(tbl)
    allruns, find = label_runs(b)
    root = pick_target_component(allruns, find)
    rows = comp_rows_of(allruns, find, root) if root is not None else {}
    a1 = sum(e - s for rs in rows.values() for (s, e) in rs)
    if root is None or a1 < 5000:
        area_by = Counter()
        for (i, s, e, lbl) in allruns: area_by[find(lbl)] += e - s
        root = area_by.most_common(1)[0][0]
        rows = comp_rows_of(allruns, find, root)
        print('  (!) 就近连通域面积%d过小, 回退最大连通域(面积%d)' % (a1, area_by[root]))
    iis = sorted(rows)
    alljs = [x for rs in rows.values() for (s, e) in rs for x in (s, e)]
    print('=== %s (fmt=%d) 主河连通域(含max位置): 面积=%d格 z=%d..%d x=%d..%d ===' % (
        tag, fmt, sum(e - s for rs in rows.values() for (s, e) in rs),
        OI + iis[0], OI + iis[-1], OJ + min(alljs), OJ + max(alljs)))
    census(tag, rows)
    comps[tag] = (mask, rows)
    print()

mask32, rows32 = comps['v32']
center = None
for di in range(0, 200):
    for i in (TI + di, TI - di):
        if i in rows32:
            rs = rows32[i]; s, e = max(rs, key=lambda r: r[1] - r[0])
            center = (s + e) // 2; rrow = i; break
    if center is not None: break
if center is None:
    print('!! 视点行附近无主河水体'); raise SystemExit
j0 = max(0, center - 150); j1 = min(SIZE, center + 150)
print('=== v32 视点窗口渲染: z %d..%d, x %d..%d (河中心取自行%d) ===' % (OI + 868, OI + 1028, OJ + j0, OJ + j1, rrow))
render(mask32, 868, 1028, j0, j1)
print()
mask29, _ = comps['v29']
print('=== v29 同窗口上半段(三自由度前对照) ===')
render(mask29, 868, 988, j0, j1)