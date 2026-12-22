# -*- coding: utf-8 -*-
# lab27-bend.py (2026-12-14): 扇贝双端显示弯验证 — C 家族第三次
# C1(半径衰减)死因升格=落差守恒: 边缘必须从带顶走到主河缘, 中心线20px拐完,
#   半径怎么调都只是把崖挪位置 -> 半径类修法对急拐结构无效, 关死。
# C2 没打中根因(嫌疑): sStar<=10 门槛把真盘肥带急拐(15-25链格)豁免成"缓斜进";
#   且只管汇入端, 出生端从未进射程。撤回"角度治不了半径"(lab18v4已证弯折藏圆头)。
# 扇贝: 物理急拐(20-30px) x 显示半径(~100px K=30) -> 边缘在急拐里竖直跳水:
#   出生端一崖 + 汇入端一崖 + 走廊=瓣身; 外弧=急拐前圆头, 内尖角=两崖根。
# 治法: 显示中心线双端提前缓弯(hermite, 切向乘弦长=Java惯例), 走廊缝渐窄成尖灭沙洲。
# 场景(真尺度缩比1/3): R_H=30 R_T=27 走廊缝4px 远距150 双端急拐16px 摆动2+1.2px异相。
import numpy as np

W, H = 420, 170
R_H, R_T = 30.0, 27.0
CORR = R_H + R_T + 4.0          # 走廊间距(缝~4px)
FAR = 150.0
C_B0, C_B1 = 80.0, 96.0         # 出生急拐(物理)
C_M0, C_M1 = 280.0, 296.0       # 汇入急拐(物理, 296=汇点)

def row_h(c):
    return 60.0 + 2.0*np.sin(c/19.0)

def env_wob(c):
    c = np.asarray(c, float)
    e = np.ones_like(c)
    e = np.where(c < 110, np.clip((c-90)/20.0, 0.0, 1.0), e)
    e = np.where(c > 260, np.clip((280-c)/20.0, 0.0, 1.0), e)
    return e

def d_phys(c):
    c = np.asarray(c, float)
    return np.where(c < C_B0, FAR,
           np.where(c < C_B1, FAR + (CORR-FAR)*0.5*(1-np.cos(np.pi*(c-C_B0)/(C_B1-C_B0))),
           np.where(c < C_M0, CORR,
           np.where(c < C_M1, CORR*0.5*(1+np.cos(np.pi*(c-C_M0)/(C_M1-C_M0))), 0.0))))

def row_t_phys(c):
    c = np.asarray(c, float)
    return row_h(c) + d_phys(c) + 1.2*np.sin(c/11.0+2.0)*env_wob(c)

def tangent_phys(c):
    dr = float(row_t_phys(np.array([c+0.5]))[0] - row_t_phys(np.array([c-0.5]))[0])
    v = np.array([dr, 1.0]); return v/np.linalg.norm(v)

def tangent_host(c):
    dr = float(row_h(np.array([c+0.5]))[0] - row_h(np.array([c-0.5]))[0])
    v = np.array([dr, 1.0]); return v/np.linalg.norm(v)

def herm2(P0, T0u, P1, T1u, n):
    # 标准三次hermite, 切向=单位向量x弦长(Java惯例)
    L = float(np.hypot(P1[0]-P0[0], P1[1]-P0[1]))
    T0 = T0u*L; T1 = T1u*L
    s = np.linspace(0.0, 1.0, n)
    h00 = 2*s**3-3*s**2+1; h10 = s**3-2*s**2+s
    h01 = -2*s**3+3*s**2; h11 = s**3-s**2
    return (h00*P0[0]+h10*T0[0]+h01*P1[0]+h11*T1[0],
            h00*P0[1]+h10*T0[1]+h01*P1[1]+h11*T1[1])

def trib_display(L_birth, L_merge):
    # 显示线 = 物理远线 + 出生hermite缓切 + 走廊物理线 + 汇入hermite缓切(终点=主河线上汇点)
    segs_r, segs_c = [], []
    c = np.arange(0.0, C_B0+0.001, 0.5)
    segs_r.append(row_t_phys(c)); segs_c.append(c)
    cb = C_B0 + L_birth
    r, cc = herm2((float(row_t_phys(np.array([C_B0]))[0]), C_B0), tangent_phys(C_B0-1.0),
                  (float(row_t_phys(np.array([cb]))[0]), cb), tangent_phys(cb+1.0),
                  max(8, int(L_birth*2)))
    segs_r.append(r); segs_c.append(cc)
    c = np.arange(cb+0.5, C_M0-L_merge+0.001, 0.5)
    segs_r.append(row_t_phys(c)); segs_c.append(c)
    cs = C_M0 - L_merge
    r, cc = herm2((float(row_t_phys(np.array([cs]))[0]), cs), tangent_phys(cs-1.0),
                  (float(row_h(np.array([C_M1]))[0]), C_M1), tangent_host(C_M1+1.0),
                  max(8, int(L_merge*2)))
    segs_r.append(r); segs_c.append(cc)
    R = np.concatenate(segs_r); C = np.concatenate(segs_c)
    o = np.argsort(C)
    return R[o], C[o]

def stamp(field, rows, cols, R):
    for r, c in zip(rows, cols):
        r0 = max(0, int(r-R-2)); r1 = min(H-1, int(r+R+2))
        c0 = max(0, int(c-R-2)); c1 = min(W-1, int(c+R+2))
        if r1 < r0 or c1 < c0: continue
        rr = np.arange(r0, r1+1)[:,None]+0.5; cc = np.arange(c0, c1+1)[None,:]+0.5
        v = np.clip(1.0-np.hypot(rr-r, cc-c)/(R+0.5), 0.0, 1.0)
        np.maximum(field[r0:r1+1, c0:c1+1], v, out=field[r0:r1+1, c0:c1+1])

def build(trib_r, trib_c):
    f = np.zeros((H, W))
    ch = np.arange(0.0, W-0.5, 0.5)
    stamp(f, row_h(ch), ch, R_H)
    stamp(f, trib_r, trib_c, R_T)
    return f > 0.5

def med5(v):
    pad = np.concatenate(([v[0]]*2, v, [v[-1]]*2))
    return np.array([np.median(pad[i:i+5]) for i in range(v.size)])

def metrics(water, label):
    bot = np.full(W, -1)
    for c in range(W):
        idx = np.nonzero(water[:, c])[0]
        if idx.size: bot[c] = idx[-1]
    use = np.array([c for c in range(40, 381) if bot[c] >= 0])
    e = med5(bot[use].astype(float))
    d1 = np.abs(np.diff(e)); d2 = np.abs(np.diff(np.diff(e)))
    gaps = []
    for c in range(120, 261):
        colw = np.nonzero(water[:, c])[0]
        if colw.size == 0: continue
        brk = np.nonzero(np.diff(colw) > 1)[0]
        runs = np.split(colw, brk+1)
        if len(runs) >= 2: gaps.append(int(runs[1][0]-runs[0][-1]-1))
    print('[%-10s] 底缘尖点(|d2|>=4)=%d max|d2|=%5.1f max|d1|=%5.1f | 走廊缝 min=%s p50=%s n=%d' % (
        label, int((d2>=4).sum()), float(d2.max()), float(d1.max()),
        (str(min(gaps)) if gaps else '-'), (str(int(np.median(gaps))) if gaps else '-'), len(gaps)))

def lie(rw, cw):
    cp = np.arange(0.0, C_M1+0.5, 0.5)
    return float(np.max(np.abs(rw - np.interp(cw, cp, row_t_phys(cp)))))

def render(water, c0, c1, r0, r1, title):
    print('--- %s ---' % title)
    for r in range(r0, r1):
        print(''.join('#' if water[r, c] else '.' for c in range(c0, c1)))

ch = np.arange(0.0, C_M1+0.5, 0.5)
w_today = build(row_t_phys(ch), ch)
r2, c2 = trib_display(90.0, 45.0);  w_a = build(r2, c2)
r3, c3 = trib_display(110.0, 60.0); w_b = build(r3, c3)

metrics(w_today, 'today')
metrics(w_a, 'bend90/45')
metrics(w_b, 'bend110/60')
print('水格: today=%d bend90/45=%+d bend110/60=%+d | 显示线偏离物理最大: 90/45=%.1fpx 110/60=%.1fpx (缩比1/3, 真盘约x3)' % (
    w_today.sum(), w_a.sum()-w_today.sum(), w_b.sum()-w_today.sum(), lie(r2, c2), lie(r3, c3)))
print('')

render(w_today, 55, 180, 76, 152, 'today 出生端 (col55-180, 行76-152, 下=瓣外侧)')
render(w_a,    55, 180, 76, 152, 'bend90/45 出生端')
render(w_today, 235, 330, 76, 152, 'today 汇入端 (col235-330)')
render(w_a,    235, 330, 76, 152, 'bend90/45 汇入端')