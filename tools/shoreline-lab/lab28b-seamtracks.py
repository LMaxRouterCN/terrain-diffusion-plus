# -*- coding: utf-8 -*-
# lab28b-seamtracks.py (2026-12-14): 真盘带生命周期测量 — 修 lab28[4] 的对象定位错
# lab28[4] 失败: 1D 跳变站点列 != 缝所在列(lab15 量尺修正"列位错开"又踩),
#   抓到的 1076/1245/774 = 主河与远处无关水面的间隙, 非贴岸缝.
# 修正: 不从站点列出发. 窗口内逐列提取水区 run, 跟踪"主 run 紧邻带 run"的
#   生命周期(出现->台地->并合), 宽度剖面直接读出:
#   台地长(宽>=60%峰连续最长段) -> maxK 参考值
#   俯冲长(末端 60%峰 -> 结束)  -> sStar 窗参考值
#   出生爬升长(首列 -> 首达 60%峰) -> 出生端弯长参考
#   delta0 估计(带中心-主run中心中位数) -> 动态帽参数(静态90会误杀真盘120-160)
import numpy as np, os, glob

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
N = 2048*2048; SENT = -32768
OJ, OI = 3584, -2560
files = [p for p in glob.glob(os.path.join(CACHE, '**', '*.tdh'), recursive=True) if (os.sep+'v32'+os.sep) in p]
target = next(p for p in files if os.path.basename(p) == '-1_2.tdh')
hlen = os.path.getsize(target) - 8*N
with open(target, 'rb') as f:
    f.seek(hlen);       elev = np.fromfile(f, '>i2', N).reshape(2048, 2048)
    f.seek(hlen + 5*N); ws   = np.fromfile(f, '>i2', N).reshape(2048, 2048)
stamped = ws != SENT
wsm = np.where(stamped, ws, 0).astype(np.float32)/8.0
water = stamped & (wsm > elev + 0.5)

def runs_of(c):
    col = np.nonzero(water[:, c])[0]
    if col.size == 0: return []
    brk = np.nonzero(np.diff(col) > 1)[0]
    return [r for r in np.split(col, brk+1) if r.size >= 2]  # 忽略 1px 噪声 run

def belt_report(seq, label):
    if not seq:
        print('    %s: 无带' % label); return
    cols = sorted(seq)
    # 存在区间(容忍 <=3 列洞)
    spans = []; s = p = cols[0]
    for c in cols[1:]:
        if c - p <= 4: p = c
        else: spans.append((s, p)); s = p = c
    spans.append((s, p))
    n = 0
    for (a, b) in spans:
        if b - a < 8: continue  # 碎屑段
        ws_ = [seq[c][1] for c in range(a, b+1) if c in seq]
        cs_ = [seq[c][0] for c in range(a, b+1) if c in seq]
        ds_ = [seq[c][2] for c in range(a, b+1) if c in seq]
        peak = max(ws_); life = b - a + 1
        terr = cur = 0
        for w in ws_:
            cur = cur+1 if w >= 0.6*peak else 0
            terr = max(terr, cur)
        birth = next((i for i, w in enumerate(ws_) if w >= 0.6*peak), 0)
        dive = 0
        for i in range(len(ws_)-1, -1, -1):
            if ws_[i] >= 0.6*peak: dive = len(ws_)-1-i; break
        print('    %s span[%d-%d] 寿命%d 台地%d 出生%d 俯冲%d 峰宽%d delta0中位%.0f (p25 %.0f p75 %.0f)' % (
            label, a, b, life, terr, birth, dive, peak,
            float(np.median(ds_)), float(np.percentile(ds_, 25)), float(np.percentile(ds_, 75))))
        n += 1
    if n == 0: print('    %s: 仅碎屑(全span<8列)' % label)

def track_site(x, z, half=160):
    c0 = x - OJ; srow = z - OI
    cl, cr = max(0, c0-half), min(2048, c0+half)
    up_seq, lo_seq = {}, {}
    for c in range(cl, cr):
        rs = runs_of(c)
        if not rs: continue
        main = min(rs, key=lambda r: min(abs(r[0]-srow), abs(r[-1]-srow), abs(r.mean()-srow)))
        mc = (main[0] + main[-1]) * 0.5
        mi = next(i for i, r in enumerate(rs) if r is main)
        if mi > 0:
            b = rs[mi-1]
            up_seq[c] = (float(b.mean()), int(b[-1]-b[0]+1), abs(b.mean()-mc))
        if mi < len(rs)-1:
            b = rs[mi+1]
            lo_seq[c] = (float(b.mean()), int(b[-1]-b[0]+1), abs(b.mean()-mc))
    print('  == x%d z%d (窗口列%d-%d) ==' % (x, z, cl, cr))
    belt_report(up_seq, '上带')
    belt_report(lo_seq, '下带')

for x, z in [(5047,-2217),(5030,-2116),(5439,-2506),(4471,-1897),(5165,-2253),(3725,-1662)]:
    track_site(x, z)