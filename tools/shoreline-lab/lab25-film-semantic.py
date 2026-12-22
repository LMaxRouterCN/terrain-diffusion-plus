# -*- coding: utf-8 -*-
# lab25-film-semantic.py (2026-12-14): 软阈值复合场前置 — 钉死薄膜场语义
# 问题: lab19 用 film = mask/255*24 反演"到溢流面深度", 语义是否精确? 原始字段是什么?
# 方法: -1_2 盘(v32)上逐字段关系核对: mask 分布 vs stamped/water/ws, 溢流面深度定义核对。
import numpy as np, struct, os, glob

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
N = 2048 * 2048; SENT = -32768

def read_any(path):
    hlen = os.path.getsize(path) - 8 * N
    with open(path, 'rb') as f:
        h = f.read(hlen)
        f.seek(hlen);       elev = np.fromfile(f, '>i2', N).reshape(2048, 2048)
        f.seek(hlen + 4*N); mask = np.fromfile(f, np.uint8, N).reshape(2048, 2048)
        f.seek(hlen + 5*N); ws   = np.fromfile(f, '>i2', N).reshape(2048, 2048)
    return struct.unpack('>5i', h[hlen-20:hlen]), elev, mask, ws

files = [p for p in glob.glob(os.path.join(CACHE, '**', '*.tdh'), recursive=True) if (os.sep + 'v32' + os.sep) in p]
target = next(p for p in files if os.path.basename(p) == '-1_2.tdh')
tail5, elev, mask, ws = read_any(target)
stamped = ws != SENT
wsm = np.where(stamped, ws, 0).astype(np.float64) / 8.0
water = stamped & (wsm > elev + 0.5)
print('[0] 盘=%s' % target.split(os.sep)[-1])
print('[1] stamped=%d water=%d | stamped内mask分布: 0:%d 1-20:%d 21-140:%d 141-255:%d' % (
    stamped.sum(), water.sum(),
    ((stamped) & (mask == 0)).sum(),
    ((stamped) & (mask >= 1) & (mask <= 20)).sum(),
    ((stamped) & (mask >= 21) & (mask <= 140)).sum(),
    ((stamped) & (mask >= 141)).sum()))
# mask 与 ws 的函数关系: 抽样 stamped 格, 看 ws-elev(水深)与 mask 的对应
sub = np.nonzero(stamped & (mask > 0))
idx = np.random.default_rng(42).choice(sub[0].size, 20000, replace=False)
rows = sub[0][idx]; cols = sub[1][idx]
depth = wsm[rows, cols] - elev[rows, cols]
mk = mask[rows, cols]
# 分 mask 层统计水深
print('[2] mask 分层水深(ws-elev, 米):')
for lo in (1, 10, 21, 30, 50, 80, 120, 141, 160, 200):
    sel = (mk >= lo) & (mk < lo + 20)
    if sel.sum() >= 30:
        d = depth[sel]
        print('   mask[%d,%d): n=%d p10=%.2f p50=%.2f p90=%.2f' % (lo, lo+20, sel.sum(),
              np.percentile(d, 10), np.percentile(d, 50), np.percentile(d, 90)))
# 溢流面深度假设检验: film = mask/255*24 是否 ≈ 溢流面高程-地形高程?
# 无独立溢流面字段, 用"邻接水格最高ws"作局部溢流面代理, 检验 film 与其残差
# --- 纯 numpy 版: 薄膜总体 + deficit/mask 映射(修正: 总体=~stamped & mask>0, 非旱章格) ---
film_all = stamped & (mask > 0)            # 盖章薄膜(有ws, 无水)
thin_all = (~stamped) & (mask > 0)          # 尾巴薄膜(无ws, 复合场原料!)
print('[1b] 薄膜总体: 盖章旱膜=%d | 尾巴膜(原料)=%d | mask>0 总=%d' % (
    film_all.sum(), thin_all.sum(), (mask > 0).sum()))
mk_t = mask[thin_all]
if mk_t.size > 0:
    print('     尾巴膜 mask 分布: p10=%d p25=%d p50=%d p75=%d p90=%d max=%d' % (
        np.percentile(mk_t, 10), np.percentile(mk_t, 25), np.percentile(mk_t, 50),
        np.percentile(mk_t, 75), np.percentile(mk_t, 90), mk_t.max()))
wsf = np.where(stamped, wsm, -9999.0)
sub2 = np.nonzero(thin_all)
n2 = sub2[0].size
idx2 = (np.random.default_rng(7).choice(n2, min(8000, n2), replace=False)
        if n2 > 8000 else np.arange(n2))
r2 = sub2[0][idx2]; c2 = sub2[1][idx2]
R = 10
defs = []; mks = []; hit = 0
for k in range(r2.size):
    r0 = max(0, int(r2[k]) - R); r1 = min(2048, int(r2[k]) + R + 1)
    c0 = max(0, int(c2[k]) - R); c1 = min(2048, int(c2[k]) + R + 1)
    m = wsf[r0:r1, c0:c1].max()
    if m > -9000:
        hit += 1
        defs.append(m - elev[int(r2[k]), int(c2[k])])   # 邻域最高水位-地形=真实到溢流面距离
        mks.append(int(mask[int(r2[k]), int(c2[k])]))
defs = np.array(defs); mks = np.array(mks)
print('[3] 尾巴膜抽样 %d 点, 邻域21格内有水 %d (%.1f%%)' % (r2.size, hit, 100.0*hit/max(1,r2.size)))
if hit > 100:
    print('    deficit(到溢流面, m): p10=%.2f p50=%.2f p90=%.2f | <=0(已在水下): %.1f%%' % (
        np.percentile(defs, 10), np.percentile(defs, 50), np.percentile(defs, 90),
        100.0 * (defs <= 0).mean()))
    print('    mask 分层 deficit(lab19公式预测=mask/255*24):')
    for lo in (1, 5, 10, 20, 30, 50, 80, 120):
        sel = (mks >= lo) & (mks < lo * 2 if lo < 5 else lo + 20)
        if sel.sum() >= 25:
            print('      mask[%d,%d): n=%d deficit p25=%.2f p50=%.2f p75=%.2f | 预测film=%.2f' % (
                lo, lo*2 if lo < 5 else lo+20, sel.sum(),
                np.percentile(defs[sel], 25), np.percentile(defs[sel], 50),
                np.percentile(defs[sel], 75), lo/255.0*24.0))
    o = np.argsort(mks)
    print('    单调性: 按 mask 升序 deficit 中位(10桶):')
    qs = np.array_split(o, 10)
    print('      ' + ' '.join('%.0f:%.1f' % (np.median(mks[q]), np.median(defs[q])) for q in qs if q.size > 0))