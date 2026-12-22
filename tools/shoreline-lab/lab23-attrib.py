# -*- coding: utf-8 -*-
# lab23-attrib.py (2026-12-14): v31/v32 water差异格 -> 24站点归因 (C2触发范围判决)
# 判决: 差异铺满11个FUSED站=每站都动了岸线但没消台阶(概念死) / 只堆个别站=门控bug(可修)。
# 混淆警告: v32还捆了二频帽(band2-cap), 其痕迹沿线散布, 用距站距离分桶分离(近站=C2, 远处=band2)。
import numpy as np, struct, os, glob

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
N = 2048 * 2048; SENT = -32768
SITES = [  # (x, z, cls) — lab22 双版并集站点表
 (3725,-1662,'SEP'),(5096,-2183,'SEP'),(4493,-1860,'SEP'),(5166,-2255,'SEP'),(5146,-2234,'SEP'),(5505,-2509,'SEP'),
 (5047,-2217,'FUSED'),(5042,-2169,'FUSED'),(4471,-1897,'FUSED'),(5030,-2116,'FUSED'),(5439,-2506,'FUSED'),
 (5380,-2455,'FUSED'),(5137,-2212,'FUSED'),(4990,-2104,'FUSED'),(3819,-1621,'FUSED'),(4485,-1797,'FUSED'),(5426,-2419,'FUSED'),
 (5373,-2412,'NONE'),(3739,-1619,'NONE'),(3682,-1609,'NONE'),(4769,-1941,'NONE'),(5463,-2530,'NONE'),
 (3941,-1648,'NONE'),(4863,-2069,'NONE'),(5494,-2486,'NONE')]

def read_any(path):
    hlen = os.path.getsize(path) - 8 * N
    with open(path, 'rb') as f:
        h = f.read(hlen)
        f.seek(hlen);       elev = np.fromfile(f, '>i2', N).reshape(2048, 2048)
        f.seek(hlen + 5*N); ws   = np.fromfile(f, '>i2', N).reshape(2048, 2048)
    return struct.unpack('>5i', h[hlen-20:hlen]), elev, ws

def load(algo):
    files = [p for p in glob.glob(os.path.join(CACHE, '**', '*.tdh'), recursive=True) if (os.sep + algo + os.sep) in p]
    t = next((p for p in files if os.path.basename(p) == '-1_2.tdh'), files[0])
    t5, elev, ws = read_any(t)
    stamped = ws != SENT
    wsm = np.where(stamped, ws, 0).astype(np.float64) / 8.0
    return t5, stamped & (wsm > elev + 0.5)

_, w31 = load('v31'); t5, w32 = load('v32')
oi, oj = t5[0], t5[1]
diff = w31 != w32
print('[0] -1_2 差异格=%d (v31水=%d v32水=%d)' % (int(diff.sum()), int(w31.sum()), int(w32.sum())))
rr, cc = np.nonzero(diff)
xs = oj + cc; zs = oi + rr
best_cls = []; best_d = []; best_i = []
for k in range(len(xs)):
    ds = [((xs[k]-sx)**2 + (zs[k]-sz)**2) ** 0.5 for (sx, sz, cl) in SITES]
    b = int(np.argmin(ds))
    best_d.append(ds[b]); best_cls.append(SITES[b][2]); best_i.append(b)
best_d = np.array(best_d)
import collections
print('[1] 距离分桶: <15格=%d | 15-30=%d | 30-60=%d | 60-120=%d | >120=%d' % (
  int((best_d < 15).sum()), int(((best_d >= 15) & (best_d < 30)).sum()), int(((best_d >= 30) & (best_d < 60)).sum()),
  int(((best_d >= 60) & (best_d < 120)).sum()), int((best_d >= 120).sum())))
cnt = collections.Counter((best_cls[k], ('<30' if best_d[k] < 30 else '>=30')) for k in range(len(best_d)))
print('[2] 归因计数(cls x 距段): %s' % dict(sorted(cnt.items())))
per = collections.Counter()
for k in range(len(best_d)):
    if best_d[k] < 40: per[(SITES[best_i[k]][0], SITES[best_i[k]][2])] += 1
print('[3] <40格捕获数(站点x, cls): %s' % sorted(per.items(), key=lambda t: -t[1]))