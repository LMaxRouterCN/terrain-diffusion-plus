# -*- coding: utf-8 -*-
# lab21-ab.py (2026-12-14): v31/v32 盘对比 + B靶点找河 + 旧chunk假说判决
# 修 lab20 bug: 显式按路径 \v31\ / \v32\ 过滤, 两版分开渲染。
# 假说: max 若在旧存档已探索区测试, chunk 用旧盘数据生成, v32 改动不可见。
#   判据: B靶点 v31 有水 v32 无水(或两版水布局差异大) -> 旧chunk假说成立。
import numpy as np, struct, os, glob

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
N = 2048 * 2048; SENT = -32768
TARGETS = [(4142, -1764, 'A-大水体边'), (4897, -4291, 'B-蜿蜒河')]

def read_any(path):
    hlen = os.path.getsize(path) - 8 * N
    with open(path, 'rb') as f:
        h = f.read(hlen)
        f.seek(hlen);       elev = np.fromfile(f, '>i2', N).reshape(2048, 2048)
        f.seek(hlen + 4*N); mask = np.fromfile(f, np.uint8, N).reshape(2048, 2048)
        f.seek(hlen + 5*N); ws   = np.fromfile(f, '>i2', N).reshape(2048, 2048)
    return struct.unpack('>5i', h[hlen-20:hlen]), elev, mask, ws

for algo in ('v31', 'v32'):
    files = [p for p in glob.glob(os.path.join(CACHE, '**', '*.tdh'), recursive=True)
             if (os.sep + algo + os.sep) in p]
    print('=== %s: %d 盘 ===' % (algo, len(files)))
    meta = []
    for p in files:
        with open(p, 'rb') as f:
            hlen = os.path.getsize(p) - 8 * N
            f.seek(hlen - 20)
            t5 = struct.unpack('>5i', f.read(20))
        meta.append((p, t5[0], t5[1]))
    for wx, wz, tag in TARGETS:
        hit = [(p, oi, oj) for (p, oi, oj) in meta if oi <= wz < oi + 2048 and oj <= wx < oj + 2048]
        if not hit:
            print(' [%s] 无盘覆盖' % tag); continue
        p, oi, oj = hit[0]
        row = wz - oi; col = wx - oj
        tail5, elev, mask, ws = read_any(p)
        stamped = ws != SENT
        wsm = np.where(stamped, ws, 0).astype(np.float64) / 8.0
        water = stamped & (wsm > elev + 0.5)
        film = mask.astype(np.float64) * 24.0 / 255.0
        # 大窗 ±100 统计: 找河
        R0 = max(0, row - 100); R1 = min(2048, row + 101)
        C0 = max(0, col - 100); C1 = min(2048, col + 101)
        big_w = water[R0:R1, C0:C1]
        print(' [%s] %s oj=%d oi=%d | ±100窗: 水格=%d' % (tag, os.path.basename(p), oj, oi, int(big_w.sum())))
        # 小窗 ±51 渲染
        r0 = max(0, row - 25); r1 = min(2048, row + 26)
        c0 = max(0, col - 25); c1 = min(2048, col + 26)
        win_w = water[r0:r1, c0:c1]; win_f = film[r0:r1, c0:c1]
        print('   ±51窗: 水格=%d dry film p25/50/75=%s' % (int(win_w.sum()),
              np.percentile(win_f[~win_w], [25, 50, 75]).round(2).tolist() if (~win_w).any() else 'n/a'))
        for r in range(r0, r1):
            s = ''.join('#' if water[r, c] else ('o' if film[r, c] > 1.5 else '.') for c in range(c0, c1))
            print('   %s%s' % (s, ' <-- 靶点' if (r0 + r.__index__() - r0 + r0) == row and False else (' <-- 靶点' if (r) == row else '')))
        print()
# 两版差异总览: 同盘名 water 差异
print('=== v31 vs v32 water 差异 (共同盘) ===')
for algo, other in (('v31', 'v32'),):
    d = {}
    for a in (algo, other):
        d[a] = {os.path.basename(p): p for p in glob.glob(os.path.join(CACHE, '**', '*.tdh'), recursive=True) if (os.sep + a + os.sep) in p}
    for name in sorted(set(d[algo]) & set(d[other])):
        _, e1, m1, w1 = read_any(d[algo][name])
        _, e2, m2, w2 = read_any(d[other][name])
        s1 = w1 != SENT; s2 = w2 != SENT
        wm1 = np.where(s1, w1, 0) / 8.0 > e1 + 0.5
        wm2 = np.where(s2, w2, 0) / 8.0 > e2 + 0.5
        diff = int((wm1 != wm2).sum())
        print(' %s: v31水=%d v32水=%d 差异格=%d' % (name, int(wm1.sum()), int(wm2.sum()), diff))