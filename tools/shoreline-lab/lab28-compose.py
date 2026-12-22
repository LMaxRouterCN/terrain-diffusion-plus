# -*- coding: utf-8 -*-
# lab28-compose.py (2026-12-14): 双端显示弯收尾验证 — 四合一
# lab27 判决: 设计绿(出生崖→缓斜/汇入崖→斜楔/缝尖灭), 指标被两个 lab bug 污染:
#   (a) H=170 地板裁剪: FAR 管(rows 194-222)全在场外, 入场瞬间底缘从主河底(73)跳到地板(169)=96px 假崖
#       (三变体 max|d1|==max|d2|==96 同值 = 指纹; 169-73=96 对账);
#   (b) 盖章水阈 0.5 砍半半径(R27→13.75): 走廊缝 32 而非 4 (p50=32 暴露).
#   剥离后真尖点 5→0 (余 2 = 假崖对). 量尺: 判据=max|d1| 坡度(d2 对陡而平滑不敏感).
# [1] 清版(H=300, 水阈 0.02): today vs bend 定数.
# [2] 同侧双带叠: A(缝4)+B(更外缝4), B 汇入弯穿越 A 走廊(四带链风险案例).
# [3] 门控规格: δ>0.5 且 ≤90(缝成形帽)/sStar∈[1,40]/持续台地≥28格/35∈[0.8δ,1.3δ].
# [4] 真盘缝剖面 6 站: 缝宽逐列跟踪 → 台地宽/俯冲长/出生过渡真实 px → 校准 sStar 门与弯长.
import numpy as np, struct, os, glob

# ========== 合成部分 ==========
W = 420
R_H, R_A, R_B = 30.0, 27.0, 24.0
CORR_A = R_H + R_A + 4.0           # A 走廊主河中心距(缝4)
CORR_B = CORR_A + R_A + R_B + 4.0  # B 走廊(更外侧, 缝4)
FAR = 150.0

def row_h(c):
    return 60.0 + 2.0*np.sin(np.asarray(c, float)/19.0)

def tr(c, c0, c1, a, b):
    c = np.asarray(c, float)
    return a + (b-a)*0.5*(1-np.cos(np.pi*np.clip((c-c0)/(c1-c0), 0, 1)))

def d_A(c):
    c = np.asarray(c, float)
    return np.where(c < 80, FAR, np.where(c < 96, tr(c, 80, 96, FAR, CORR_A),
           np.where(c < 280, CORR_A, np.where(c < 296, tr(c, 280, 296, CORR_A, 0.0), 0.0))))

def d_B(c):
    c = np.asarray(c, float)
    return np.where(c < 100, FAR, np.where(c < 116, tr(c, 100, 116, FAR, CORR_B),
           np.where(c < 330, CORR_B, np.where(c < 340, tr(c, 330, 340, CORR_B, 0.0), 0.0))))

def line_A(c):
    c = np.asarray(c, float)
    return row_h(c) + d_A(c) + 1.2*np.sin(c/11.0+2.0)

def line_B(c):
    c = np.asarray(c, float)
    return row_h(c) + d_B(c) + 1.5*np.sin(c/13.0+5.0)

def tangent_of(f, c):
    dr = float(f(np.array([c+0.5]))[0] - f(np.array([c-0.5]))[0])
    v = np.array([dr, 1.0]); return v/np.linalg.norm(v)

def herm2(P0, T0u, P1, T1u, n):
    # 三次hermite, 切向=单位向量x弦长(Java惯例)
    L = float(np.hypot(P1[0]-P0[0], P1[1]-P0[1]))
    T0 = T0u*L; T1 = T1u*L
    s = np.linspace(0, 1, n)
    h00 = 2*s**3-3*s**2+1; h10 = s**3-2*s**2+s
    h01 = -2*s**3+3*s**2; h11 = s**3-s**2
    return (h00*P0[0]+h10*T0[0]+h01*P1[0]+h11*T1[0],
            h00*P0[1]+h10*T0[1]+h01*P1[1]+h11*T1[1])

def display_line(line, c_birth, L_birth, c_dive, L_merge, c_end):
    # 显示线 = 物理远段 + 出生hermite(把物理拐拉伸) + 走廊物理段 + 汇入hermite(终点=主河线)
    segs_r, segs_c = [], []
    c = np.arange(0.0, c_birth+0.001, 0.5); segs_r.append(line(c)); segs_c.append(c)
    cb = c_birth + L_birth
    r, cc = herm2((float(line(np.array([c_birth]))[0]), c_birth), tangent_of(line, c_birth-1.0),
                  (float(line(np.array([cb]))[0]), cb), tangent_of(line, cb+1.0), max(8, int(L_birth*2)))
    segs_r.append(r); segs_c.append(cc)
    cs = c_dive - L_merge
    c = np.arange(cb+0.5, cs+0.001, 0.5); segs_r.append(line(c)); segs_c.append(c)
    r, cc = herm2((float(line(np.array([cs]))[0]), cs), tangent_of(line, cs-1.0),
                  (float(row_h(np.array([c_end]))[0]), c_end), tangent_of(row_h, c_end+1.0), max(8, int(L_merge*2)))
    segs_r.append(r); segs_c.append(cc)
    R = np.concatenate(segs_r); C = np.concatenate(segs_c)
    o = np.argsort(C); return R[o], C[o]

def stamp(field, rows, cols, R, H):
    for r, c in zip(rows, cols):
        r0 = max(0, int(r-R-2)); r1 = min(H-1, int(r+R+2))
        c0 = max(0, int(c-R-2)); c1 = min(W-1, int(c+R+2))
        if r1 < r0 or c1 < c0: continue
        rr = np.arange(r0, r1+1)[:,None]+0.5; cc = np.arange(c0, c1+1)[None,:]+0.5
        v = np.clip(1.0-np.hypot(rr-r, cc-c)/(R+0.5), 0, 1)
        np.maximum(field[r0:r1+1, c0:c1+1], v, out=field[r0:r1+1, c0:c1+1])

def build(H, tubes):
    f = np.zeros((H, W))
    ch = np.arange(0.0, W-0.5, 0.5)
    stamp(f, row_h(ch), ch, R_H, H)
    for rows, cols, R in tubes:
        stamp(f, rows, cols, R, H)
    return f > 0.02   # 修 bug(b): 有效水半径恢复为 R

def med5(v):
    pad = np.concatenate(([v[0]]*2, v, [v[-1]]*2))
    return np.array([np.median(pad[i:i+5]) for i in range(v.size)])

def cusp_metric(water, tag):
    top = np.full(W, -1); bot = np.full(W, -1)
    for c in range(W):
        idx = np.nonzero(water[:, c])[0]
        if idx.size: top[c], bot[c] = idx[0], idx[-1]
    parts = []
    for name, e0 in (('top', top), ('bot', bot)):
        use = np.array([c for c in range(40, 381) if e0[c] >= 0])
        e = med5(e0[use].astype(float))
        d1 = np.abs(np.diff(e)); d2 = np.abs(np.diff(np.diff(e)))
        parts.append('%s:尖点%d max|d1|=%.1f' % (name, int((d2 >= 4).sum()), float(d1.max())))
    print('[%-7s] %s' % (tag, ' | '.join(parts)))

def render(water, c0, c1, r0, r1, title):
    print('--- %s ---' % title)
    for r in range(r0, r1):
        print(''.join('#' if water[r, c] else '.' for c in range(c0, c1)))

chA = np.arange(0.0, 296.0, 0.5); chB = np.arange(0.0, 340.0, 0.5)
A_phys = (line_A(chA), chA, R_A)
B_phys = (line_B(chB), chB, R_B)
A_disp = display_line(line_A, 80.0, 90.0, 280.0, 45.0, 296.0) + (R_A,)
B_disp = display_line(line_B, 100.0, 90.0, 330.0, 60.0, 340.0) + (R_B,)

print('[1] 清版单带(H=300, 水阈修):')
H1 = 300
cusp_metric(build(H1, [A_phys]), 'today')
cusp_metric(build(H1, [A_disp]), 'bend')
print('[1b] 同侧双带叠(H=300):')
w2t = build(H1, [A_phys, B_phys])
w2b = build(H1, [A_disp, B_disp])
cusp_metric(w2t, 'today2')
cusp_metric(w2b, 'bend2')
print('    水格: today2=%d bend2=%+d' % (int(w2t.sum()), int(w2b.sum())-int(w2t.sum())))
render(w2t, 75, 195, 96, 192, 'today2 出生端(col75-195 行96-192): A/B 双崖+双缝')
render(w2b, 75, 195, 96, 192, 'bend2  出生端: 双缓斜+缝渐开')
render(w2t, 228, 352, 72, 140, 'today2 汇入端(col228-352 行72-140): A崖+B穿A走廊')
render(w2b, 228, 352, 72, 140, 'bend2  汇入端: 双楔+B缓穿')

print('[3] 门控规格验证(合成 d 曲线, 判据: δ>0.5且≤90 / sStar∈[1,40] / 持续台地≥28格/35∈[0.8δ,1.3δ]):')
def med7(v):
    v = list(v)
    pad = [v[0]]*3 + v + [v[-1]]*3
    return np.array([np.median(pad[i:i+7]) for i in range(len(v))])

def gate_test(d, label):
    ds = med7(d)
    K = len(ds)-1
    delta0 = float(np.median(ds[15:min(K, 60)+1]))
    if delta0 <= 0.5:
        print('  %-9s: delta0=%.1f -> SKIP(无台地)' % (label, delta0)); return
    sStar = -1
    for k in range(len(ds)):
        if ds[k] >= 0.85*delta0: sStar = k; break
    win = ds[sStar+3:sStar+38] if sStar >= 0 else np.array([])
    plat = int(np.sum((win >= 0.8*delta0) & (win <= 1.3*delta0))) if win.size else 0
    ok = 1 <= sStar <= 40 and plat >= 28 and delta0 <= 90.0
    why = []
    if delta0 > 90.0: why.append('delta超帽')
    if not (1 <= sStar <= 40): why.append('sStar=%d' % sStar)
    if plat < 28: why.append('台地%d/35' % plat)
    print('  %-9s: delta0=%5.1f sStar=%3d 台地=%2d/35 -> %s%s' % (
        label, delta0, sStar, plat, 'RESHAPE' if ok else 'SKIP', (' ('+','.join(why)+')') if why else ''))

K = 130; kk = np.arange(K+1)
rise = lambda n, d: d*np.sin(np.pi/2*np.clip(np.arange(n)/max(1, n-1), 0, 1))
gate_test(np.concatenate([rise(23, 60), 60+5*np.sin(kk[23:]/5.0)]), '走廊+俯冲')
gate_test(120.0*kk/K, '斜进')
gate_test(np.concatenate([rise(23, 60), 60+10*np.sin(kk[23:]/4.0)]), 'meander走廊')
gate_test(np.concatenate([rise(20, 60), np.full(8, 60.0), np.full(K-27, 150.0)]), '短台地')

print('[4] 真盘缝剖面(v32 -1_2.tdh):')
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

def seam_report(x, z, half=110):
    c0 = x - OJ; srow = z - OI
    def gaps_at(c):
        col = np.nonzero(water[:, c])[0]
        if col.size < 2: return []
        brk = np.nonzero(np.diff(col) > 1)[0]
        runs = np.split(col, brk+1)
        return [((a[-1]+b[0])*0.5, int(b[0]-a[-1]-1)) for a, b in zip(runs[:-1], runs[1:])]
    gs0 = gaps_at(c0)
    if not gs0:
        print('  x%d: 站点列无旱缝' % x); return
    center0, w0 = min(gs0, key=lambda t: abs(t[0]-srow))
    for direction in (1, -1):
        c = c0; center = center0; seq = []
        for step in range(half):
            gs = gaps_at(c)
            if not gs: seq.append(0); break
            gc, w = min(gs, key=lambda t: abs(t[0]-center))
            if abs(gc-center) > 22: seq.append(-1); break
            center = gc; seq.append(w)
            if w > 15: break
            c += direction
            if not 0 <= c < 2048: break
        ws_ = [v for v in seq if v > 0]
        plat = int(np.median(ws_)) if ws_ else -1
        tail = 0
        for v in reversed(seq):
            if v in (0, -1): continue
            if v >= max(2, int(0.8*plat)): break
            tail += 1
        extra = ''
        if seq and seq[-1] > 15:
            op = 0
            for v in reversed(seq[:-1]):
                if v <= 6: break
                op += 1
            extra = ' | 开口过渡=%d cols' % op
 
        print('  x%d dir%+d: 站点缝w=%d 台地p50=%d 收窄段=%d cols%s' % (x, direction, w0, plat, tail, extra))
        print('    序列: %s' % ','.join(str(v) for v in seq[:64]))

for x, z in [(5047,-2217),(5030,-2116),(5439,-2506),(4471,-1897),(5165,-2253),(3725,-1662)]:
    print('  == x%d z%d ==' % (x, z))
    seam_report(x, z)