# -*- coding: utf-8 -*-
# lab46-braided-stats.py v2 (2026-12-23): 辫状河 Phase 0 定量探针(复用 lab45 管线, lab45 已入库不改)。
#
# v1 教训: ①锚点单点容错太弱(4/5 落点非湿, v35-v37 几何重排挪位) -> v2 改 +-20 格窗内 A 最大湿格;
#   ②B 河盘内 A 被盘边截断(坑段 0.465 vs 校准行 flow med=5.25, ~1/10) -> v2 输出 A 沿程剖面,
#      C_needed 判读须乘每河截断因子(校准行值/盘内值)后手算复核;
#   ③输出全 ASCII(GBK 管道, v1 的 km2 上标/比较符乱码)。
#
# 盘内 A 与游戏 flow 的关系: 游戏 flow(校准行)=跨盘真实汇流; 盘内 acc=单盘重建, 河流上游出盘即截断。
# 判别器 C_needed = S * A^GAMMA: A 低估 -> C_needed 低估(触发域低估), 判读时按河别校准。
# 输出 S 来自刻蚀后床面(lab45 同法), v37 盘=现行出厂形态。
#
# 用法: python lab46-braided-stats.py [-1_2]
import os, sys, struct, time
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')  # GBK 控制台写不出特殊符号, 输出已全 ASCII 化但保留此行保险
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location('lab45', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lab45-braided-gate.py'))
L = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(L)

GAMMA = 0.44                                # 判别线指数(BRAIDED-DESIGN.md, 文献量级先验)
A_VISIBLE = 2.0                             # km2, "像样的河"门槛
S_VISIBLE = 0.005
WALK_STEPS = 400                            # 锚点顺流追走步数(约 2km, 覆盖坑->南池全程)
SEARCH_R = 20                               # 锚点搜索窗半径(格, 100m)

# 锚点表: (名字, x, z)。坐标映射 row=(z-originI)/m, col=(x-originJ)/m(坑历轮探针已验证)。
ANCHORS = [
    ('A大河tp',    3787.0, -1612.0),  # 投诉锚河 tp 点(v34 时代坐标, 河可能已挪位, 靠窗搜索兜)
    ('A河隔板段',  3900.0, -1600.0),  # 隔板案浅河床段(3798,-1583..3935,-1612)中部
    ('B河上游坑',  4861.0, -2029.0),  # 坑(v34 旧账, B 河上段参照)
    ('B河中段',    4900.0, -2150.0),  # 坑下游主槽
    ('B河南池口',  4850.0, -2260.0),  # 南池(湖豁免段)出口附近
    ('NW山簇',     4000.0, -2480.0),  # C=0.03 档玩家域触发簇样本
    ('东南大河',   5419.0,  2090.0),  # 大河域 C_needed max 持有者(玩家域外)
]

def read_origins(path):
    raw = open(path, 'rb').read(125)
    return (struct.unpack('>i', raw[105:109])[0],
            struct.unpack('>i', raw[109:113])[0])

def main():
    tile = sys.argv[1] if len(sys.argv) > 1 else '-1_2'
    path = L.find_disk(tile)
    d = L.read_disk(path)
    oI, oJ = read_origins(path)
    m = d['metres']
    print('tile %s: originI=%d originJ=%d metres=%.1fm (world x=%.0f..%.0f z=%.0f..%.0f)'
          % (tile, oI, oJ, m, oJ, oJ + L.N_SIDE * m, oI, oI + L.N_SIDE * m))
    wet = (d['mask'] >= 140)
    wet_idx = np.nonzero(wet)[0]
    print('wet cells: %d' % len(wet_idx))

    t0 = time.time()
    filled, parent, order = L.fill_sinks(d['elev'])
    down, down_k = L.build_routing(filled, parent)
    acc = L.accumulate(down, order)
    print('pipeline(sinks+route+acc): %.1fs' % (time.time() - t0))

    # 坡度: lab45 同法(湿格下游 S_STEPS 步落差/弧长)
    step_len = np.array([m * (L.SQRT2 if (abs(L.DR[k]) + abs(L.DC[k])) == 2 else 1.0)
                         for k in range(8)])
    len_of_cell = step_len[np.maximum(down_k, 0)] * (down_k >= 0)
    cur = wet_idx.copy()
    has_next = down[cur] >= 0
    dist = np.zeros(len(wet_idx), dtype=np.float64)
    for _ in range(L.S_STEPS):
        dist += np.where(has_next, len_of_cell[cur], 0.0)
        cur = np.where(has_next, down[cur], cur)
        has_next = has_next & (down[cur] >= 0)
    slope = np.maximum(filled[wet_idx] - filled[cur], 0.0) / np.maximum(dist, 1e-9)

    # A: 径流 1.0(=盘内汇流面积, 与游戏 flow 同单位但盘边截断)
    cell_km2 = m * m / 1e6
    A = acc[wet_idx] * cell_km2
    C_need = slope * np.power(np.maximum(A, 1e-6), GAMMA)
    A_full = np.zeros(L.N);  A_full[wet_idx] = A
    S_full = np.zeros(L.N);  S_full[wet_idx] = slope
    Cn_full = np.zeros(L.N); Cn_full[wet_idx] = C_need
    print('A[in-tile]: med=%.4g p90=%.4g p99=%.4g max=%.4g km2 | S: med=%.4g p90=%.4g max=%.4g'
          % (np.median(A), np.percentile(A, 90), np.percentile(A, 99), A.max(),
             np.median(slope), np.percentile(slope, 90), slope.max()))
    print('[calibration ref tile: flow min/med/max = 0.915/5.25/57.8 km2, slope max 0.192]')

    # --- 锚点: +-SEARCH_R 格窗内 A 最大湿格起步, 顺流追走, A/S 沿程剖面 ---
    print('\n== anchors (window +-%d cells, walk %d steps) ==' % (SEARCH_R, WALK_STEPS))
    anchor_c = {}
    for name, x, z in ANCHORS:
        r = int(round((z - oI) / m)); c = int(round((x - oJ) / m))
        if not (0 <= r < L.N_SIDE and 0 <= c < L.N_SIDE):
            print('%-10s: out of tile (skip)' % name); anchor_c[name] = None; continue
        # +-R 窗内 A 最大湿格(主槽最稳起点, 抗几何挪位/岸缘/干岛)
        r0, r1 = max(0, r - SEARCH_R), min(L.N_SIDE, r + SEARCH_R + 1)
        c0, c1 = max(0, c - SEARCH_R), min(L.N_SIDE, c + SEARCH_R + 1)
        win = np.zeros((L.N_SIDE, L.N_SIDE), dtype=bool)
        win[r0:r1, c0:c1] = True
        cand = np.nonzero(win.ravel() & wet)[0]
        if len(cand) == 0:
            print('%-10s: no wet cell in +-%d window (skip)' % (name, SEARCH_R)); anchor_c[name] = None; continue
        i0 = int(cand[np.argmax(A_full[cand])])
        rr0, cc0 = i0 // L.N_SIDE, i0 % L.N_SIDE
        # 顺流追走
        seq = []
        cc = i0
        for _ in range(WALK_STEPS):
            if cc < 0 or not wet[cc]:
                break
            seq.append(cc)
            cc = int(down[cc])
        if len(seq) < 10:
            print('%-10s: walk only %d steps (dead end?) A=%.3g S=%.4g'
                  % (name, len(seq), A_full[i0], S_full[i0])); anchor_c[name] = None; continue
        seq = np.array(seq, dtype=np.int64)
        a_s, s_s, cn_s = A_full[seq], S_full[seq], Cn_full[seq]
        j = int(np.argmax(cn_s))
        ja = int(np.argmax(a_s))
        # A 剖面: 起点/1/3/2/3/终点 + 最大点
        n = len(seq)
        prof = 'A: %.3g -> %.3g -> %.3g -> %.3g (max %.3g @step%d)' % (
            a_s[0], a_s[n // 3], a_s[2 * n // 3], a_s[-1], a_s.max(), ja)
        print('%-10s: start(%d,%d) %d steps | %s | S med=%.4g max=%.4g | C_need max=%.4g (@step%d: A=%.3g S=%.4g)'
              % (name, rr0, cc0, n, prof, np.median(s_s), s_s.max(), cn_s.max(), j, a_s[j], s_s[j]))
        anchor_c[name] = float(cn_s.max())

    # --- 触发格 A 分布(可见性) ---
    print('\n== trigger A dist (in-tile A, conservative lower bound) ==')
    print('%-6s %7s %8s %8s %8s %9s %11s' % ('C', 'n_trig', 'A_med', 'A_p90', 'A_max', 'A>=2km2', 'andS>=.005'))
    for C in (0.02, 0.03, 0.05, 0.08, 0.15, 0.3):
        trig = slope > C * np.power(np.maximum(A, 1e-6), -GAMMA)
        n = int(trig.sum())
        if n == 0:
            print('%-6g %7d  none' % (C, n)); continue
        At, St = A[trig], slope[trig]
        print('%-6g %7d %8.4g %8.4g %8.4g %9d %11d'
              % (C, n, np.median(At), np.percentile(At, 90), At.max(),
                 int((At >= A_VISIBLE).sum()), int(((At >= A_VISIBLE) & (St >= S_VISIBLE)).sum())))

    # --- 大河域 + 可见辫状粗域 ---
    big = A >= 20.0
    if big.any():
        jj = int(np.argmax(np.where(big, C_need, -1.0)))
        cell = int(wet_idx[jj])
        rr, cc2 = cell // L.N_SIDE, cell % L.N_SIDE
        print('\nbig-river zone(A>=20km2): %d cells | S med=%.4g p90=%.4g max=%.4g | C_need max=%.4g @(%d,%d)'
              % (int(big.sum()), np.median(slope[big]), np.percentile(slope[big], 90),
                 slope[big].max(), C_need[big].max(), oJ + cc2 * m, oI + rr * m))
    realm = (A >= A_VISIBLE) & (slope >= S_VISIBLE)
    if realm.any():
        print('visible-braid realm(A>=%.1f & S>=%.3f): %d cells | A med=%.3g max=%.3g | S med=%.4g max=%.4g | C_need med=%.4g max=%.4g'
              % (A_VISIBLE, S_VISIBLE, int(realm.sum()), np.median(A[realm]), A[realm].max(),
                 np.median(slope[realm]), slope[realm].max(),
                 np.median(C_need[realm]), C_need[realm].max()))
    else:
        print('visible-braid realm(A>=%.1f & S>=%.3f): 0 cells' % (A_VISIBLE, S_VISIBLE))

if __name__ == '__main__':
    main()