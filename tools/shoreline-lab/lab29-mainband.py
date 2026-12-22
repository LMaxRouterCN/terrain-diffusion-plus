# -*- coding: utf-8 -*-
# lab29-mainband.py — 主河整条岸线段结构三盘对比(择主测量: 主河拐角弧 vs 贴岸带)
# 2026-12-15 投, 测量max视点所在tile -1_2 (x3584..5631, z-2560..-511)。
# 背景: max投诉原话(纸条锚): "河岸不是直线也不是曲线,整条河像30度的扇形左右左右拼起来的,河岸是一段一段括号"。
# 12-11机制v2(记忆122): 等宽显示带沿D8整数斜率折线摊开, 拐角外岸=圆弧, 相邻弧相交切割=扇瓣。
# 12-13竞争诊断(记忆125): 真身=近级支流平行贴岸显示带。本lab用数据择主。
# 三盘: v29(三自由度前基线) vs v31(三自由度: 曲率二频段+宽度沿程调制±15%+两岸不对称) vs v32(现役, =v31+C2汇流肩)。
# 关键问题: [1] v31/v32岸线段结构与v29是否纹丝不动 → 宽度调制±15%对括号是否无效(max已眼见v32仍括号)
#          [2] 贴岸带在本tile的面积戏份 → 择主
# 口径: mask>=140=河芯盖章(v30判决沿用); mask>0=足印全域(含外缘带)。两口径都测。
# 盘格式: fmt>=8头109B(77B+8float), 否则77B; 体=elev short[2N]+biomes short[2N]+mask byte[N]+ws short[2N]+snow byte[N]; 全大端。
import os, struct, re
from collections import Counter

CACHE = r"E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30"
SEG = r"\tile-2048-halo-128\seed-fa21cf3b2db81b9\scale-6\sources-unrestricted\k30.0\g5.0"
TILES = [
    ('v29基线',     CACHE + r"\v29" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8\-1_2.tdh", 29),
    ('v31三自由度', CACHE + r"\v31" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8-m24.0-0.4-wm0.15-7.0-bo0.08-2.5-bi0.05-6.0\-1_2.tdh", 31),
    ('v32现役',     CACHE + r"\v32" + SEG + r"\mw11.0-ma1.6-mv0.42-mm8-m24.0-0.4-wm0.15-7.0-bo0.08-2.5-bi0.05-6.0\-1_2.tdh", 32),
]
SIZE = 2048
N = SIZE * SIZE
RUN1 = re.compile(b'\x01+')

def read_mask(path):
    # 读盘头定fmt, 按fmt选头长, 校验文件总长=头+8N, 抽取mask数组
    with open(path, 'rb') as f:
        h = f.read(12)
        fmt, = struct.unpack('>i', h[4:8])
        algo, = struct.unpack('>i', h[8:12])
        headlen = 117 if fmt >= 10 else (113 if fmt >= 9 else (109 if fmt >= 8 else 77))   # 头长: fmt>=10=117B(v34,+1float ccs), fmt>=9=113B, fmt>=8=109B, else=77B
        act = os.path.getsize(path)
        assert act == headlen + 8 * N, '文件长 %d != 期望 %d, 头长判断可能错' % (act, headlen + 8 * N)
        f.seek(headlen + 4 * N)  # 跳过 elev(2N)+biomes(2N)
        m = f.read(N)
        assert len(m) == N
    return fmt, algo, m

def analyze(mask, th, label):
    # 岸线=每行(z)最宽水体的左右边缘; 段结构=相邻行边缘差分的连续同值段(整数斜率长直段=括号侧边)
    tbl = bytes(1 if v >= th else 0 for v in range(256))
    binz = mask.translate(tbl)
    allruns = []
    for i in range(SIZE):
        row = binz[i * SIZE:(i + 1) * SIZE]
        allruns.append([(m.start(), m.end()) for m in RUN1.finditer(row)])
    L = []; R = []; W = []
    for rs in allruns:
        if not rs:
            L.append(None); R.append(None); W.append(None); continue
        best = max(rs, key=lambda r: r[1] - r[0])
        L.append(best[0]); R.append(best[1] - 1); W.append(best[1] - best[0])
    ws = [w for w in W if w is not None]
    print('  [%s] 水行=%d/2048' % (label, len(ws)))
    if not ws:
        print('    无水体'); return
    srt = sorted(ws)
    # 主河门限自适应: 最宽水体p95的一半; 若主行不足100行则退到中位数
    MAIN_T = max(8, int(0.5 * srt[int(0.95 * (len(srt) - 1))]))
    mainflag = [w is not None and w >= MAIN_T for w in W]
    if sum(mainflag) < 100:
        MAIN_T = max(8, srt[len(srt) // 2])
        mainflag = [w is not None and w >= MAIN_T for w in W]
    nmain = sum(mainflag)
    if nmain == 0:
        print('    无主行'); return
    mw = sorted(w for w, f_ in zip(W, mainflag) if f_)
    main_area = sum(mw)
    idx = [i for i, f_ in enumerate(mainflag) if f_]
    print('    主行=%d(MAIN_T=%d) 宽 min=%d med=%d p90=%d max=%d | 主带面积=%d | z=%d..%d' % (
        nmain, MAIN_T, mw[0], mw[len(mw)//2], mw[int(0.9*(len(mw)-1))], mw[-1], main_area, idx[0], idx[-1]))
    # 贴岸带嫌疑: 仅主行内, 非主水体的旁侧run(宽2..80, 距主带边缘<=30格)
    side_rows = 0; side_cells = 0
    for i, rs in enumerate(allruns):
        if not mainflag[i] or len(rs) < 2: continue
        best = max(rs, key=lambda r: r[1] - r[0])
        row_side = 0
        for s, e in rs:
            if (s, e) == best: continue
            w = e - s
            if w < 2 or w > 80: continue
            d = max(s - best[1], best[0] - e)  # run在主带右侧取s-右端, 左侧取左端-e
            if d <= 30: row_side += w
        if row_side: side_rows += 1; side_cells += row_side
    print('    贴岸带嫌疑: 行=%d 面积=%d格 (占主带%.1f%%)' % (side_rows, side_cells, 100.0 * side_cells / main_area))
    for side_name, seq in (('L', L), ('R', R)):
        # 差分序列: 相邻两行均为主行才算, 否则断(None)
        d = []
        for i in range(SIZE - 1):
            d.append(seq[i+1] - seq[i] if (mainflag[i] and mainflag[i+1]) else None)
        hist = Counter(x for x in d if x is not None)
        top = sorted(hist.items(), key=lambda kv: -kv[1])[:8]
        segs = []; i = 0
        while i < len(d):
            if d[i] is None: i += 1; continue
            j = i
            while j < len(d) and d[j] == d[i]: j += 1
            segs.append((d[i], j - i)); i = j
        b = Counter()
        for dv, ln in segs:
            b['1' if ln == 1 else ('2-3' if ln <= 3 else ('4-7' if ln <= 7 else '8+'))] += ln
        tot = sum(b.values())
        segs.sort(key=lambda s: -s[1])
        print('    %s岸 diff top8: %s' % (side_name, top))
        print('      段数=%d 行占比: 1=%d%% 2-3=%d%% 4-7=%d%% 8+=%d%% | 最长3段(斜率x行数): %s' % (
            len(segs), round(100*b['1']/max(tot,1)), round(100*b['2-3']/max(tot,1)),
            round(100*b['4-7']/max(tot,1)), round(100*b['8+']/max(tot,1)), segs[:3]))

for name, path, algo_exp in TILES:
    fmt, algo, mask = read_mask(path)
    print('=== %s (fmt=%d algo=%d 期望%d) ===' % (name, fmt, algo, algo_exp))
    cnt = Counter(mask)
    topv = sorted(cnt.items(), key=lambda kv: -kv[1])[:12]
    print('  mask值top12: %s' % topv)
    analyze(mask, 140, 'th=140 河芯')
    analyze(mask, 1, 'th=1 足印')
    print()