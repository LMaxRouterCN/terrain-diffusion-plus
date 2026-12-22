# -*- coding: utf-8 -*-
# lab36-turns.py — 轮角签名对照 (轮278, 接 lab35).
# lab35 判读: 中尺度摆幅 v32->v34 基本不变(河曲, 本应不变), 三版均无高频锯齿(d2n~0.01),
#   但 lab35 量的是"摆幅/谱", 投诉的是"等角交替"规律性, 仪器不对症; 且连续门±60在汇口
#   断链, 覆盖仅~105/800行.
# 本脚本直接编码投诉签名 "整条河像30度的扇形左右左右拼起来的":
#   岸线序列 -> 6行非重叠LSQ斜率窗(窗宽=lab31实测扇贝半周期6-12行, 再宽会把30°转角抹平)
#   -> 相邻窗转角Δ(度) -> (a)|Δ|分带直方图 (b)|Δ|>=8的左右交替率
#   签名在 = |Δ|集中20-40°带 + 交替率远超50%; 修复成 = 该带占比降 + 交替率回落~50%.
# 覆盖修正: 去掉中心连续门(汇口不断链), 只留宽度门90..400, 断行>3切碎片, >=16行池化.
# 局限: 只覆盖z向流动段(x向河段岸线对z多值, 碎片化后自然排除); 宽300-400的湖岸行会混入(圆岸, 稀释信号).
# 读盘层 read_mask/build 与 lab35 逐字相同(轮277实证). [长期记忆: 138 长文件create事故教训: 单次写入保持<120行]
import struct, re, math
from collections import Counter

CACHE = r"E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30"
SEG = r"\tile-2048-halo-128\seed-fa21cf3b2db81b9\scale-6\sources-unrestricted\k30.0\g5.0"
V29 = CACHE + r"\v29" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8\-1_2.tdh"
V32 = CACHE + r"\v32" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8-m24.0-0.4-wm0.15-7.0-bo0.08-2.5-bi0.05-6.0\-1_2.tdh"
V34 = CACHE + r"\v34" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8-m24.0-0.4-wm0.15-7.0-bo0.08-2.5-bi0.05-6.0-ts1.0-ccs3.5\-1_2.tdh"  # 段名 lab33 实证(轮272)
SIZE = 2048; N = SIZE * SIZE
TI, TJ = 948, 203
Z0, Z1 = TI - 400, TI + 400
RUN1 = re.compile(b'\x01+')
TBL = bytes(1 if v >= 140 else 0 for v in range(256))
W = 6   # 转角窗宽(行)

def read_mask(path):
    # 按版本选头长, 跳到 mask 段 (lab35 同款)
    with open(path, 'rb') as f:
        h = f.read(12)
        fmt, = struct.unpack('>i', h[4:8])
        headlen = 117 if fmt >= 10 else (113 if fmt >= 9 else (109 if fmt >= 8 else 77))
        f.seek(headlen + 4 * N)
        return f.read(N)

def build(b):
    # 4连通域并查集 + 就近选 max 位置水域 (lab35 同款)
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

def trace_ungated(rows):
    # 只留宽度门 90..400 取最宽 run, 不设中心连续门(汇口不断链, 交给碎片化处理)
    chain = {}
    for i in sorted(rows):
        if not (Z0 <= i <= Z1): continue
        cands = [(s, e) for (s, e) in rows[i] if 90 <= e - s <= 400]
        if not cands: continue
        s, e = max(cands, key=lambda r: r[1] - r[0])
        chain[i] = (s, e - 1)
    return chain

def fragments(chain):
    # 断行>3 切开, 保留 >=16 行碎片(够出 >=2 个转角)
    ks = sorted(chain)
    parts = []; cur = []
    for k in ks:
        if cur and k - cur[-1] > 3: parts.append(cur); cur = []
        cur.append(k)
    if cur: parts.append(cur)
    return [p for p in parts if len(p) >= 2 * W + 4]

def turns(seq):
    # 6行非重叠LSQ斜率 -> 相邻窗转角(度). 转角噪声 σ≈5.6°(量化), 对30°信号SNR足够
    n = len(seq) // W
    if n < 2: return []
    angs = []
    for w in range(n):
        zz = [w * W + t for t in range(W)]; yy = seq[w * W:(w + 1) * W]
        mz = sum(zz) / W; my = sum(yy) / W
        sxy = sum((z - mz) * (y - my) for z, y in zip(zz, yy))
        szz = sum((z - mz) ** 2 for z in zz)
        angs.append(math.degrees(math.atan((sxy / szz) if szz else 0.0)))
    return [angs[k + 1] - angs[k] for k in range(n - 1)]

BANDS = [(0, 8), (8, 20), (20, 40), (40, 60), (60, 999)]   # 20-40 = "30度扇形"目标带
for tag, path in (('v29', V29), ('v32', V32), ('v34', V34)):
    rows = build(read_mask(path).translate(TBL))
    chain = trace_ungated(rows)
    frags = fragments(chain)
    for nm in ('LR', 'M'):   # LR=左右岸池化(投诉对象), M=中心线(样条作用对象, 参考)
        allt = []; alt = 0; pairs = 0
        for p in frags:
            seqs = ([chain[k][0] for k in p], [chain[k][1] for k in p]) if nm == 'LR' \
                   else ([(chain[k][0] + chain[k][1]) / 2.0 for k in p],)
            for seq in seqs:
                t = turns(seq)
                allt += t
                s = [d for d in t if abs(d) >= 8]   # 交替率只在明确转角上算, 噪声转角不入
                for k in range(len(s) - 1):
                    pairs += 1
                    if s[k] * s[k + 1] < 0: alt += 1
        if not allt:
            print('=== %s %s: 碎片%d 覆盖%d行 无样本 ===' % (tag, nm, len(frags), len(chain))); continue
        bands = Counter()
        for d in allt:
            for (a, b) in BANDS:
                if a <= abs(d) < b: bands[(a, b)] += 1; break
        print('=== %s %s: 碎片%d 覆盖%d行 转角n=%d mean|d|=%.1f 交替率=%d/%d=%.0f%% 带计 %s 20-40占%.0f%% ===' % (
            tag, nm, len(frags), len(chain), len(allt), sum(abs(d) for d in allt) / len(allt),
            alt, pairs, (100.0 * alt / pairs if pairs else 0),
            ' '.join('%d-%d:%d' % (a, b, bands[(a, b)]) for (a, b) in BANDS),
            100.0 * bands[(20, 40)] / len(allt)))