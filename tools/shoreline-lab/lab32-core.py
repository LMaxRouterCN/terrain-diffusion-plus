# -*- coding: utf-8 -*-
# lab32-core.py (2026-12-17): 角点根因判别 — 侵蚀v33水mask恢复中心线骨架, 在角点处看结构形态.
# 背景: v33切向平滑实证生效(116k mask px差异)但角点晶格不动(23→21). 量纲账: Hermite基切向项
#   位移上限=4/27×|T|(clamp1.35)≈0.4px, 水边线轮廓本体未动; mask差异主体=reachShape谷地肩层
#   (L953切向→法线偏移), elev/ws差异=水位解算连带. 角点间距28-46px + "括号带圆头"=胶囊几何签名
#   + L1156自曝现smoothCenterlineGeometry=archive29"无密集重采样"版 → 嫌疑=中心线顶点带~35px折角.
# 方法: v33盘-1_2.tdh → water(lab26同款判据) → 全tile 9邻域方形侵蚀N(k)表
#   (N(k)/N(1)≈(R-k)/(R-1) → 由末个N(k)≥0.22N(1)的k反解章半径R) → 深核/浅核
#   → 四站窗口渲染(.=旱 #=水 +=浅核 @=深核 *=角点), 角点5x5落位自检+沿程间距.
# 判读: 角点处骨架=急拐→顶点折角(修=沿链弧长重采样, archive29先例); =两核汇合Y→多带并缝(C2类);
#   =粗细跳变→半径跳变.
import numpy as np, os, glob

CACHE = (r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10'
         r'\terrain-diffusion-cache\hydrology\k30\v33')
SENT = -32768; OJ, OI = 3584, -2560   # [坐标换算] 盘col = 世界x - OJ; 盘row = 世界z - OI(= z + 2560)

hits = [p for p in glob.glob(os.path.join(CACHE, '**', '*.tdh'), recursive=True)
        if os.path.basename(p) == '-1_2.tdh']
assert len(hits) == 1, hits
N = 2048 * 2048
hlen = os.path.getsize(hits[0]) - 8 * N   # 头长=总长-8N反推, 天然格式无关(同lab26)
with open(hits[0], 'rb') as f:
    f.seek(hlen);         elev = np.fromfile(f, '>i2', N).reshape(2048, 2048)
    f.seek(hlen + 5 * N); ws   = np.fromfile(f, '>i2', N).reshape(2048, 2048)
wsm = np.where(ws != SENT, ws, 0).astype(np.float32) / 8.0
water = (ws != SENT) & (wsm > elev + 0.5)   # 与lab26同款水判据, 保证角点坐标落位一致
print('v33盘: %s' % hits[0])
print('水px=%d' % int(water.sum()))

def erode1(m):   # 9邻域方形腐蚀一步
    p = np.pad(m, 1)
    return (p[:-2,:-2] & p[:-2,1:-1] & p[:-2,2:] & p[1:-1,:-2] & p[1:-1,1:-1] & p[1:-1,2:]
            & p[2:,:-2] & p[2:,1:-1] & p[2:,2:])

def erode(m, k):
    for _ in range(k):
        m = erode1(m)
    return m

# --- 侵蚀谱: N(k)/N(1) ≈ (R-k)/(R-1), 取末个 N(k)≥0.22·N(1) 的 k 反解 R ---
counts = []
m = water
for _ in range(24):
    m = erode1(m)
    counts.append(int(m.sum()))
n1 = counts[0]
print('侵蚀谱N(k)/N(1): ' + ' '.join('%d:%.2f' % (k + 1, c / max(n1, 1)) for k, c in enumerate(counts)))
ks = [k for k in range(1, 25) if counts[k - 1] >= 0.22 * n1]
k_star = max(ks) if ks else 1
R_est = (k_star - 0.22) / 0.78
k_use = max(3, k_star - 2); k_lo = min(k_use, 5)
print('k_star=%d → 估章半径R≈%.1f; 深核k_use=%d, 浅核k_lo=%d' % (k_star, R_est, k_use, k_lo))
core_deep = erode(water, k_use)
core_lo = erode(water, k_lo)

# --- 四站(v33角点=轮186 lab26实测输出) ---
SITES = [
    ('F-x5047(四带叠链)', 5047, -2217, [(1460, -2213), (1460, -2179)]),
    ('F-x4471(max_tp点)', 4471, -1897,
     [(919, -1933), (920, -1934), (910, -1869), (911, -1870), (913, -1896), (914, -1897)]),
    ('F-x5380', 5380, -2455, [(1793, -2442), (1826, -2389), (1827, -2390)]),
    ('S-x5165', 5165, -2253,
     [(1549, -2300), (1550, -2301), (1582, -2258), (1583, -2250), (1584, -2250),
      (1552, -2212), (1553, -2212), (1557, -2216)]),
]

for name, sx, sz, corners in SITES:
    sc, sr = sx - OJ, sz - OI
    pts = [(cx, cz - OI) for cx, cz in corners]          # (col, row)
    r0 = min(sr, min(r for _, r in pts)) - 8
    r1 = max(sr, max(r for _, r in pts)) + 8
    c0 = max(0, sc - 44); c1 = min(2047, sc + 44)
    stride = 2 if (r1 - r0) > 60 else 1                  # 高窗隔行采样省上下文(近垂直河岸判读无损)
    rows = list(range(r0, r1 + 1, stride))
    star = {}
    for col, row in pts:                                  # 角点吸附到最近渲染行
        star[(min(rows, key=lambda r: abs(r - row)), col)] = True
    print('\n=== %s  col %d..%d  row %d..%d (stride%d)  .旱 #水 +浅核 @深核 *角 ==='
          % (name, c0, c1, r0, r1, stride))
    print('      ' + ''.join(str((c // 10) % 10) for c in range(c0, c1 + 1)))
    for r in rows:
        buf = []
        for c in range(c0, c1 + 1):
            if (r, c) in star: buf.append('*')
            elif core_deep[r, c]: buf.append('@')
            elif core_lo[r, c]: buf.append('+')
            elif water[r, c]: buf.append('#')
            else: buf.append('.')
        print('%5d %s' % (r, ''.join(buf)))
    ok = 0
    for col, row in pts:
        if water[max(0, row - 2):row + 3, max(0, col - 2):col + 3].any(): ok += 1
    rs = sorted(set(row for _, row in pts))
    gaps = [b - a for a, b in zip(rs, rs[1:]) if b - a >= 4]
    print('角点落位: %d/%d 邻域含水 | 角点行%s | 间距%s | 间距/2R=%s'
          % (ok, len(pts), rs, gaps, ['%.1f' % (g / (2 * R_est)) for g in gaps] if gaps else '-'))