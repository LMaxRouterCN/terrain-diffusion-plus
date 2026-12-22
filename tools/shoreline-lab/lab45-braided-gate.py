# -*- coding: utf-8 -*-
# lab45-braided-gate.py (2026-12-22): 辫状河 Phase 0 探针 (BRAIDED-DESIGN.md §1)。
# 盘侧重建每河格流量 A 与坡度 S, Leopold 判别线 S > C·A^(-gamma) 触发域扫描+缩图。
#
# v37 头 125B 实测布局(2026-12-22 dump 钉死): magic@0 fmt=12@4 algo=37@8 seed@12 scale@20
#   bool@24 tileI@25 tileJ@29 K@33 G@37 mw@41 ma@45 mv@49 mm@53(int) m2@57 0.4@61
#   wm0.15@65 wm7@69 bo0.08@73 cut2.5@77 bi@81 6.0@85 rb2000@89 ccs@93
#   pb5.0@97 drs1.0@101 originI@105 originJ@109 tileSize@113 halo@117 n@121, 数组@125。
#
# 版本史: v2 邻居移位反向(越界崩溃) -> v3 修正 -> v4 填洼+flood序平地路由+带内索引序
#   汇流(两bug: 带内序与路由序矛盾丢水 + (w,r,c)等高tie-break使平地链可指晚弹格/成环,
#   实测 A med=2格 碎片化) -> v5 填洼记parent(洪水来向), 平地格路由parent(排水树无环),
#   汇流=弹出序降序单遍(证明: 严格更低必先弹+parent因果先弹→全部down指早弹格=拓扑序),
#   实测健康(A max=16.6km²@r0.37 vs 校准行57.8, 跨盘截断预期内) ->
#   v5.1 判读发现 B河在判别线上(A~5km², S~0.014: C=0.01触发/C=0.03压线不触发),
#   C 的标定=产品决策, 缩图改双 C(0.03/0.01) + 玩家域矩形统计。
#
# 玩家域矩形(eyeball级映射 row=(z+2560)/5, col=(x-3584)/5):
#   盘行 0..256 (z -2560..-1280) x 盘列 0..384 (x 3584..5504)
#   覆盖: B河(row56..106, col248..313) + A河投诉段(row185..198, col40..70) + 坑(row106, col255)。
#
# 用法:
#   python lab45-braided-gate.py --dump -1_2        # 头 160B hex(布局验证)
#   python lab45-braided-gate.py --tiles -1_2       # 主探针(单盘, 双缩图+玩家域统计, 约 15s)
#   python lab45-braided-gate.py --all              # 全盘(仅数字, 不出图, 慢)
import os, sys, struct, argparse, math, time, heapq
import numpy as np

ROOT = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30\v37'
N_SIDE = 2048
N = N_SIDE * N_SIDE
SQRT2 = math.sqrt(2.0)
DR = (-1,-1,-1, 0, 0, 1, 1, 1)
DC = (-1, 0, 1,-1, 1,-1, 0, 1)
GAMMA = 0.44  # 判别线指数默认(文献量级先验, C 由扫描定)
C_SWEEP = (0.003, 0.01, 0.03, 0.1, 0.3)  # 数量级跨三档
C_DRAWS = (0.03, 0.01)   # 缩图判别线两档: 文献量级 + B河临界档
RUNOFFS = (0.18, 0.37, 0.56)
S_STEPS = 200  # 坡度下游步数, ~1000-1400m 对齐 reachSlope 半基线量级
# 玩家域矩形(盘行/盘列范围): B河+A河+坑全覆盖
FOCUS_R = (0, 256)
FOCUS_C = (0, 384)
# 方向查找表: (dr+1)*3+(dc+1) -> k; 中心(4)与无效=-1
KMAP = np.full(9, -1, dtype=np.int8)
for _k in range(8):
    KMAP[(DR[_k]+1)*3 + (DC[_k]+1)] = _k

def find_disk(tile):
    for dp, _, fns in os.walk(ROOT):
        if tile + '.tdh' in fns:
            return os.path.join(dp, tile + '.tdh')
    raise FileNotFoundError(tile + ' (在 v37 下未找到)')

def read_disk(path):
    raw = open(path, 'rb').read()
    total = len(raw)
    H = total - 8 * N
    if not (100 <= H <= 200):
        raise ValueError('头长异常 H=%d total=%d' % (H, total))
    fmt, algo = struct.unpack('>ii', raw[4:12])
    seed = struct.unpack('>q', raw[12:20])[0]
    scale = struct.unpack('>i', raw[20:24])[0]
    K, G = struct.unpack('>ff', raw[33:41])
    metres = max(1.0, 30.0 / scale)
    elev = np.frombuffer(raw, dtype='>i2', count=N, offset=H).astype(np.float64)
    mask = np.frombuffer(raw, dtype=np.uint8, count=N, offset=H + 4*N)
    ws = np.frombuffer(raw, dtype='>i2', count=N, offset=H + 5*N).astype(np.float64)
    return dict(path=path, total=total, H=H, fmt=fmt, algo=algo, seed=seed, scale=scale,
                K=K, G=G, metres=metres, elev=elev, mask=mask, ws=ws)

def dump_header(path):
    raw = open(path, 'rb').read(160)
    print('== 头 160B dump: %s ==' % os.path.basename(path))
    for i in range(0, 160, 16):
        row = raw[i:i+16]
        hx = ' '.join('%02x' % b for b in row)
        asc = ''.join(chr(b) if 32 <= b < 127 else '.' for b in row)
        print('%04x  %s  |%s|' % (i, hx, asc))

def fill_sinks(elev):
    """Priority flood 填洼。返回 (filled, parent, order)。
    filled: 洼地填到溢流面; parent[cell]=发现该格的已弹出格(洪水来向), 边界环=-1;
    order[cell]=弹出序号(小=先弹=更低或更近出口)。
    海格不抬不填, 原样参与(全局最低, 天然出口方向)。单盘约 13s。"""
    E = elev.reshape(N_SIDE, N_SIDE).copy()
    visited = np.zeros((N_SIDE, N_SIDE), dtype=bool)
    par = np.full(N, -1, dtype=np.int64)
    order = np.zeros(N, dtype=np.int64)
    heap = []
    # 边界环入堆(含海边界, 海面是全局最低优先弹出)
    for c in range(N_SIDE):
        for r in (0, N_SIDE - 1):
            heapq.heappush(heap, (E[r, c], r, c)); visited[r, c] = True
    for r in range(1, N_SIDE - 1):
        for c in (0, N_SIDE - 1):
            heapq.heappush(heap, (E[r, c], r, c)); visited[r, c] = True
    counter = 0
    while heap:
        w, r, c = heapq.heappop(heap)
        i = r * N_SIDE + c
        order[i] = counter; counter += 1
        for k in range(8):
            nr, nc = r + DR[k], c + DC[k]
            if 0 <= nr < N_SIDE and 0 <= nc < N_SIDE and not visited[nr, nc]:
                visited[nr, nc] = True
                if E[nr, nc] < w:
                    E[nr, nc] = w    # 洼地填到当前洪水位
                par[nr * N_SIDE + nc] = i
                heapq.heappush(heap, (E[nr, nc], nr, nc))
    return E.ravel(), par, order

def build_routing(filled, parent):
    """D8: 严格更低邻居按落差(drop*8, >=8); 无更低邻居的平地格路由到 parent
    (等高, 弹出严格更早, 排水树无环); 海格(filled<=0)死端; 都没有 -> -1。
    返回 (down int64[N], down_k int64[N])。"""
    E = filled.reshape(N_SIDE, N_SIDE)
    land = E > 0.0
    best_score = np.full((N_SIDE, N_SIDE), -1e30)
    best_k = np.full((N_SIDE, N_SIDE), -1, dtype=np.int8)
    for k in range(8):
        NE = np.full((N_SIDE, N_SIDE), np.inf)
        # NE[r,c]=E[r+dr,c+dc]: 自身域=有方向k邻居的格, 邻居域=自身+偏移
        r_dst = slice(max(0, -DR[k]), N_SIDE - max(0, DR[k]))
        c_dst = slice(max(0, -DC[k]), N_SIDE - max(0, DC[k]))
        r_src = slice(max(0, DR[k]), N_SIDE - max(0, -DR[k]))
        c_src = slice(max(0, DC[k]), N_SIDE - max(0, -DC[k]))
        NE[r_dst, c_dst] = E[r_src, c_src]
        drop = E - NE                        # >0 严格更低; <=0 或域外一律 -1e30
        score = np.where(drop > 0, drop * 8.0, -1e30)
        score = np.where(land, score, -1e30)  # 海格不参与落差路由
        upd = score > best_score
        best_score = np.where(upd, score, best_score)
        best_k = np.where(upd, np.int8(k), best_k)
    down_k = best_k.ravel()
    valid = down_k >= 0
    kk = np.where(valid, down_k, 0)
    r = np.arange(N) // N_SIDE
    c = np.arange(N) - r * N_SIDE
    nr = r + np.array(DR, dtype=np.int64)[kk]
    nc = c + np.array(DC, dtype=np.int64)[kk]
    down = np.where(valid, nr * N_SIDE + nc, -1).astype(np.int64)
    # 平地格(无更低邻居): 路由到 parent(洪水来向)
    flat = (down < 0) & (parent >= 0)
    down[flat] = parent[flat]
    # 海格死端(河入海终止)
    down[filled <= 0.0] = -1
    # 统一重算方向码(平地 parent 路由方向=发现方向的反向, 步长同级)
    dr = np.where(down >= 0, down // N_SIDE - r, 0)
    dc = np.where(down >= 0, down % N_SIDE - c, 0)
    down_k = np.where(down >= 0, KMAP[(dr + 1) * 3 + (dc + 1)].astype(np.int64), -1)
    return down, down_k

def accumulate(down, order):
    """弹出序降序单遍串行 = 全局拓扑序。
    正确性: 严格更低的格弹出键更小必先弹(非降弹出引理); parent 因果上先于子弹出;
    -> 所有 down 指向弹出更早的格, 降序遍历时上游必已定型。零丢失零环路。"""
    acc = np.ones(N, dtype=np.float64)
    cells_by_pop = np.empty(N, dtype=np.int64)
    cells_by_pop[order] = np.arange(N)      # cells_by_pop[弹出序号] = 格索引
    for cc in cells_by_pop[::-1]:            # 最晚弹出(最上游)先处理
        d = down[cc]
        if d >= 0:
            acc[d] += acc[cc]
    return acc

def probe_tile(tile, draw=True):
    t0 = time.time()
    path = find_disk(tile)
    d = read_disk(path)
    print('\n===== 盘 %s (fmt=%d algo=%d H=%dB scale=%d K=%.1f G=%.1f metres=%.1fm) ====='
          % (tile, d['fmt'], d['algo'], d['H'], d['scale'], d['K'], d['G'], d['metres']))
    elev, mask, ws = d['elev'], d['mask'], d['ws']
    wet = mask >= 140
    print('湿格(mask>=140): %d' % wet.sum())
    if wet.sum() == 0:
        print('无河, 跳过')
        return
    # 1. 填洼(慢步骤)
    print('填洼中(priority flood, 约 13s)...')
    filled, parent, order = fill_sinks(elev)
    print('填洼完成: %.1fs, 抬升格数=%d' % (time.time() - t0, int((filled > elev).sum())))
    # 2. 路由 + 3. 汇流
    down, down_k = build_routing(filled, parent)
    acc = accumulate(down, order)
    print('路由+汇流: %.1fs' % (time.time() - t0))
    # 4. 坡度: 湿格子集下游 S_STEPS 步
    step_len = np.array([d['metres'] * (SQRT2 if (abs(DR[k])+abs(DC[k])) == 2 else 1.0) for k in range(8)])
    len_of_cell = step_len[np.maximum(down_k, 0)] * (down_k >= 0)
    wet_idx = np.nonzero(wet)[0]
    cur = wet_idx.copy()
    has_next = down[cur] >= 0
    dist = np.zeros(len(wet_idx), dtype=np.float64)
    for _ in range(S_STEPS):
        dist += np.where(has_next, len_of_cell[cur], 0.0)
        cur = np.where(has_next, down[cur], cur)
        has_next = has_next & (down[cur] >= 0)
    slope = np.maximum(filled[wet_idx] - filled[cur], 0.0) / np.maximum(dist, 1e-9)
    # 5. 判别线扫描(全盘)
    cell_km2 = d['metres'] * d['metres'] / 1e6
    Awet_all = acc[wet_idx] * cell_km2
    for runoff in RUNOFFS:
        A = Awet_all * runoff
        line = []
        for C in C_SWEEP:
            trig = slope > C * np.power(np.maximum(A, 1e-6), -GAMMA)
            line.append('%g:%5.2f%%(%d)' % (C, 100.0 * trig.sum() / max(len(A), 1), int(trig.sum())))
        print('径流系数 %.2f: A[湿格] med=%.3g max=%.3g km2 | 触发率 ' % (runoff, np.median(A), A.max())
              + ' '.join(line))
    print('A[湿格] P99=%.3g km2 (r=0.37)' % np.percentile(Awet_all * 0.37, 99))
    print('S[湿格] med=%.4g max=%.4g (B河校准行参照: flow max 57.8km2, slope max 0.192)'
          % (np.median(slope), slope.max()))
    # 5b. 玩家域矩形统计(盘行 0..256 x 盘列 0..384): B河/A河/坑全覆盖
    if draw:
        A = Awet_all * 0.37
        r_wet = wet_idx // N_SIDE
        c_wet = wet_idx % N_SIDE
        in_focus = (r_wet >= FOCUS_R[0]) & (r_wet < FOCUS_R[1]) & (c_wet >= FOCUS_C[0]) & (c_wet < FOCUS_C[1])
        print('玩家域(盘行%d-%d x 盘列%d-%d): 湿格 %d / 全盘 %d (%.1f%%)'
              % (FOCUS_R[0], FOCUS_R[1], FOCUS_C[0], FOCUS_C[1],
                 in_focus.sum(), len(wet_idx), 100.0 * in_focus.sum() / len(wet_idx)))
        for C in C_SWEEP:
            thr = C * np.power(np.maximum(A, 1e-6), -GAMMA)
            tf = (slope > thr) & in_focus
            print('  玩家域触发 C=%g: %d 格' % (C, tf.sum()))
    # 6. 双 C 缩图(1/32): .=湿 #=触发 ~=湖(ws-elev>3m)
    if draw:
        A = Awet_all * 0.37
        lakeish = (ws - elev) > 3.0
        T_all = {}
        for C in C_DRAWS:
            thr = C * np.power(np.maximum(A, 1e-6), -GAMMA)
            t = np.zeros(N, dtype=bool)
            t[wet_idx] = slope > thr
            T_all[C] = t.reshape(N_SIDE, N_SIDE)
        Wm = wet.reshape(N_SIDE, N_SIDE)
        L = lakeish.reshape(N_SIDE, N_SIDE)
        step = 32
        for C in C_DRAWS:
            T = T_all[C]
            print('缩图 1/32 C=%g (=湿 #=触发/r0.37 ~=湖):' % C)
            for r in range(0, N_SIDE, step):
                row = []
                for c in range(0, N_SIDE, step):
                    if T[r:r+step, c:c+step].any(): row.append('#')
                    elif Wm[r:r+step, c:c+step].any(): row.append('.')
                    elif L[r:r+step, c:c+step].any(): row.append('~')
                    else: row.append(' ')
                print(''.join(row))
    print('耗时: %.1fs' % (time.time() - t0))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dump', default=None, help='盘名如 -1_2, 打印头 160B')
    ap.add_argument('--tiles', default=None, help='逗号分隔盘名')
    ap.add_argument('--all', action='store_true')
    args = ap.parse_args()
    if args.dump:
        dump_header(find_disk(args.dump))
        return
    tiles = []
    if args.tiles:
        tiles = [t.strip() for t in args.tiles.split(',')]
    elif args.all:
        tiles = sorted({os.path.splitext(f)[0] for dp, _, fns in os.walk(ROOT) for f in fns if f.endswith('.tdh')})
    else:
        tiles = ['-1_2']  # 默认: 投诉河+B河+坑全在盘
    for t in tiles:
        try:
            probe_tile(t, draw=not args.all)
        except Exception as ex:
            print('盘 %s 失败: %r' % (t, ex))

if __name__ == '__main__':
    main()