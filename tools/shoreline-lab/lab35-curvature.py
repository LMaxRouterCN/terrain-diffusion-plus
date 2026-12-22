# -*- coding: utf-8 -*-
# lab35-curvature.py — 岸线小尺度形态学对照 (轮277 重写版; 轮276 首次 create 发生生成事故, 作废).
# 背景: lab31 的直段/拐角检测器对平滑斜线产生碎片伪影, 上轮 v34 读数(直段变多/拐角变尖)疑为伪影.
# 本脚本改用对位移鲁棒的小尺度指标, 全部在各自版本自己的追踪链内部计算, 不做跨版本坐标对齐.
# 量法: 岸线 x(z) -> 31行盒式滑动平均去趋势(周期>=60行的河曲被剥掉, <=30行的小尺度结构保留)
#       -> 残差 r 上量五指标:
#   rms  = sqrt(mean(r^2))          摆动幅度(含网格量化底噪 ~0.29px)
#   ma5  = r 再做5行平滑后的 rms    中频摆动能量 — 主判决指标(量化锯齿周期2行, 被5行平滑抹掉)
#   flip = 残差符号翻转率(每100行)  陷阱指标: 纯量化噪声天然~50, 必须与 rms 同读
#   acf  = 残差归一化自相关         acf1=平滑度; lag2..25 的峰=扇贝周期存在性(预期 v32 在 12..24)
#   d2n  = 二阶差分能量/残差方差    标尺(修正): 锯齿~16, 白噪声~6, 周期16波~0.15, 周期6波~1.1
# 读盘层 read_mask/build/trace/split_parts 与 lab31 逐字相同(已实证, 勿改).
import struct, re, math

CACHE = r"E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30"
SEG = r"\tile-2048-halo-128\seed-fa21cf3b2db81b9\scale-6\sources-unrestricted\k30.0\g5.0"
V29 = CACHE + r"\v29" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8\-1_2.tdh"
V32 = CACHE + r"\v32" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8-m24.0-0.4-wm0.15-7.0-bo0.08-2.5-bi0.05-6.0\-1_2.tdh"
V34 = CACHE + r"\v34" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8-m24.0-0.4-wm0.15-7.0-bo0.08-2.5-bi0.05-6.0-ts1.0-ccs3.5\-1_2.tdh"  # 段名 lab33 实证(轮272)
SIZE = 2048; N = SIZE * SIZE
TI, TJ = 948, 203            # max 位置: z-1612, x3787 (块坐标 -> tile 内行/列)
Z0, Z1 = TI - 400, TI + 400  # 普查窗口
RUN1 = re.compile(b'\x01+')
TBL = bytes(1 if v >= 140 else 0 for v in range(256))   # mask 字节 >=140 = 水

def read_mask(path):
    # 按版本号选头长, 跳到 mask 段 (lab31 同款)
    with open(path, 'rb') as f:
        h = f.read(12)
        fmt, = struct.unpack('>i', h[4:8])
        headlen = 117 if fmt >= 10 else (113 if fmt >= 9 else (109 if fmt >= 8 else 77))
        f.seek(headlen + 4 * N)   # 跳 elev(2N)+biomes(2N)
        return f.read(N)

def build(b):
    # 4连通域并查集 + 就近选含 max 位置的水域 (lab31 同款)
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
    # 每行取宽 90..400 的最宽 run 为主 run, 中心列连续门 ±60 (lab31 同款)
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

def split_parts(chain):
    # 断链切分: 间隔>5行断开, 保留长度>=40 的段链 (lab31 主循环逻辑抽成函数)
    ks = sorted(chain)
    if not ks: return []
    parts = []; cur = [ks[0]]
    for k in ks[1:]:
        if k - cur[-1] > 5: parts.append(cur); cur = [k]
        else: cur.append(k)
    parts.append(cur)
    return [p for p in parts if len(p) >= 40]

DT = 31; MA = 5   # 去趋势窗口 / 中频平滑窗口 (行)

def metrics(seq):
    # seq: 岸线列号序列(int 或 float). 返回 rms, ma5, flip, acf{lag:val}, d2n
    n = len(seq)
    half = DT // 2
    trend = [sum(seq[max(0, k - half):min(n, k + half + 1)]) / (min(n, k + half + 1) - max(0, k - half)) for k in range(n)]
    r = [seq[k] - trend[k] for k in range(n)]
    m = len(r)
    rms = math.sqrt(sum(v * v for v in r) / m)
    h2 = MA // 2
    sm = [sum(r[max(0, k - h2):min(m, k + h2 + 1)]) / (min(m, k + h2 + 1) - max(0, k - h2)) for k in range(m)]
    ma5 = math.sqrt(sum(v * v for v in sm) / m)
    flip = 100.0 * sum(1 for k in range(m - 1) if r[k] * r[k + 1] < 0) / (m - 1)
    mean_r = sum(r) / m
    rr = [v - mean_r for v in r]
    var = sum(v * v for v in rr)
    acf = {}
    for lag in range(1, 26):
        if lag >= m: break
        acf[lag] = (sum(rr[k] * rr[k + lag] for k in range(m - lag)) / var) if var > 0 else 0.0
    d2n = (sum((rr[k + 1] - 2 * rr[k] + rr[k - 1]) ** 2 for k in range(1, m - 1)) / var / (m - 2)) if (m >= 3 and var > 0) else 0.0
    return rms, ma5, flip, acf, d2n

# 主循环: 每版本 -> 追踪链 -> 段链 -> 每段链每岸一行 (v29 若仅1条段链则少几行, 输出<=21行)
for tag, path in (('v29', V29), ('v32', V32), ('v34', V34)):
    mask = read_mask(path)
    rows = build(mask.translate(TBL))
    chain = trace(rows)
    parts = split_parts(chain)
    print('=== %s: 段链%d条(各行数 %s) ===' % (tag, len(parts), [len(p) for p in parts]))
    for pi, p in enumerate(parts):
        for nm in ('L', 'R', 'M'):
            if nm == 'L': seq = [chain[k][0] for k in p]
            elif nm == 'R': seq = [chain[k][1] for k in p]
            else: seq = [(chain[k][0] + chain[k][1]) / 2.0 for k in p]
            rms, ma5, flip, acf, d2n = metrics(seq)
            peak = max(((l, v) for l, v in acf.items() if 2 <= l <= 25), key=lambda t: t[1], default=(0, 0.0))
            acfs = ' '.join('a%d=%+.2f' % (l, acf[l]) for l in (3, 6, 12, 18, 24) if l in acf)
            print('  #%d %s n=%d rms=%.2f ma5=%.2f flip=%.0f %s peak(l%d)=%+.2f d2n=%.2f' % (
                pi, nm, len(p), rms, ma5, flip, acfs, peak[0], peak[1], d2n))