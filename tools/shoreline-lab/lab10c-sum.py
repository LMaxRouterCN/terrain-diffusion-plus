# -*- coding: utf-8 -*-
# lab10c-sum.py (2026-12-13): 三算子对决 — 硬max vs 门控smax vs 和场(加法融合)
# lab10b 教训: 跳变本体=圆盘帽横切圆头在邻河岸上方掠过→悬空窄条→粘连时刻min接管,
#   跳幅≈支流帽直径; smax填谷只提前粘连时刻(帽更早→跳更大, k↑跳幅↑实测吻合).
# 和场假设: 等值线鞍点X交叉(分叉角有限)替代粘连奇点; 汇流区自动加宽(宽度守恒涌现);
#   单河区A+0不变; 近距平行河融合=辫状河. 未验证: 交叉突变是否温和到d2<3.
# 场景1: 主河y60 R8 col120-460 + 上支流(280,6)->(388,60)R5 + 下支流(380,120)->(410,60)R4
#        + 垂直支流(440,20)->(440,57)R3.5 (90度极端入角, 帽左缘最陡)
# 场景2: 主河 + 平行河A y44 R5 (gap9: 和0.5不融合,对照) + 平行河B y50 R5 (gap3: 和≈0.5融合,辫状)
# 指标: 顶/底边尖点(d2>=3)+列号 / 全线max|d2| / 干净段漂移(场景1 col130-270, 平行河外)
#       / 平行河融合 / 边缘序列 / top2近似 vs 全和偏差 / 场值>1统计
import numpy as np, math

ROWS, COLS = 160, 520

def line_samples(c0, r0, c1, r1, step=0.2):
    d = math.hypot(c1-c0, r1-r0); m = max(1, int(math.ceil(d/step)))
    return [(c0+(c1-c0)*t/m, r0+(r1-r0)*t/m) for t in range(m+1)]

def stamp(samples, radius, out):
    for (c, r) in samples:
        c0=max(0,int(c-radius-2)); c1=min(COLS-1,int(c+radius+2))
        r0=max(0,int(r-radius-2)); r1=min(ROWS-1,int(r+radius+2))
        if r1<r0 or c1<c0: continue
        rr=np.arange(r0,r1+1)[:,None]+0.5; cc=np.arange(c0,c1+1)[None,:]+0.5
        v = np.clip(1.0 - np.hypot(rr-r, cc-c)/(radius+0.5), 0.0, 1.0)
        np.maximum(out[r0:r1+1, c0:c1+1], v, out=out[r0:r1+1, c0:c1+1])

def smax(a, b, k):
    h = np.clip(0.5 + 0.5*(a-b)/k, 0.0, 1.0)
    return a*h + b*(1.0-h) + k*h*(1.0-h)

def edges(m, anchor=60):
    top = np.full(m.shape[1], np.nan); bot = np.full(m.shape[1], np.nan)
    for c in range(m.shape[1]):
        idx = np.nonzero(m[:, c] > 0.5)[0]
        if idx.size == 0: continue
        brk = np.nonzero(np.diff(idx) > 1)[0]
        runs = np.split(idx, brk + 1)
        cand = [r for r in runs if r[0] <= anchor <= r[-1]]
        if cand: top[c], bot[c] = cand[0][0], cand[0][-1]
    return top, bot

def report(tag, t, b, clean=slice(130, 271)):
    def cusp(e):
        d2 = np.abs(np.diff(np.diff(e)))
        cols = [int(x)+2 for x in np.nonzero(d2 >= 3)[0]]
        md = float(np.nanmax(d2)) if np.isfinite(d2).any() else 0.0
        return cols, md
    tc, tmd = cusp(t); bc, bmd = cusp(b)
    drift = float(np.nanmax(np.abs(t[clean] - t[clean])))  # 同算子内无基准, 见配对打印
    print('[%s] 顶尖点%d 列%s d2=%.1f | 底尖点%d d2=%.1f' % (tag, len(tc), tc[:8], tmd, len(bc), bmd))
    return t, b

# ---------- 场景1 ----------
A=np.zeros((ROWS,COLS)); T1=np.zeros((ROWS,COLS)); T2=np.zeros((ROWS,COLS)); V=np.zeros((ROWS,COLS))
stamp(line_samples(120,60,460,60), 8.0, A)
stamp(line_samples(280,6,388,60), 5.0, T1)
stamp(line_samples(380,120,410,60), 4.0, T2)
stamp(line_samples(440,20,440,57), 3.5, V)
print('[场景1] 主河y60 R8 | 上支R5 26.6度 | 下支R4 | 垂直支R3.5 @col440')
fields = [A, T1, T2, V]

base = np.zeros((ROWS,COLS))
for f in fields: np.maximum(base, f, out=base)
bt, bb = report('BASE 硬max', *edges(base))

sm = np.zeros((ROWS,COLS)); sm = fields[0].copy()
for f in fields[1:]: sm = np.where((sm>0.01)&(f>0.01), smax(sm,f,0.8), np.maximum(sm,f))
st, sb = report('SMAX k=0.8', *edges(sm))

full = np.zeros((ROWS,COLS))
for f in fields: full += f
ft, fb = report('SUM 全和', *edges(full))
print('  [SUM] 场值>1格数 %d | 编码封顶影响: mask饱和区=河核重叠' % int((full>1.0).sum()))

# top-2 近似: 每格取最大两个场之和
stack = np.stack(fields)
part = np.partition(stack, -2, axis=0)
top2 = part[-1] + part[-2]
tt, tb = report('TOP2和', *edges(top2))
diff = np.abs(top2 - full)
print('  [TOP2 vs 全和] max|差| %.4f (三场同格交叠区截断)' % float(diff.max()))

# 单河区不变性: 场景1无平行河, col130-270 应处处=BASE
for tag, m in (('SMAX', sm), ('SUM', full), ('TOP2', top2)):
    d = np.abs(edges(m)[0] - bt); clean = slice(130, 271)
    print('  [%s] 单河段(col130-270)漂移 max %.2f' % (tag, float(np.nanmax(np.abs(edges(m)[0][clean]-bt[clean])))))

print('[顶边 cols364-400] base :', ' '.join('%d'%x for x in bt[364:401]))
print('[顶边 cols364-400] SUM  :', ' '.join('%d'%x for x in ft[364:401]))
print('[底边 cols390-428] base :', ' '.join('%d'%x for x in bb[390:429]))
print('[底边 cols390-428] SUM  :', ' '.join('%d'%x for x in fb[390:429]))
print('[顶边 cols432-452 垂直支流] base :', ' '.join('%d'%x for x in bt[432:453]))
print('[顶边 cols432-452 垂直支流] SUM  :', ' '.join('%d'%x for x in ft[432:453]))

# 汇流加宽验证: 上支汇口下方主河宽度 vs 上方 (SUM vs BASE)
w_up_b = bb[360] - bt[360]; w_dn_b = bb[390] - bt[390]
w_up_s = fb[360] - ft[360]; w_dn_s = fb[390] - ft[390]
print('[汇口加宽] BASE 上游%g 下游%g | SUM 上游%g 下游%g | 理论sqrt(8^2+5^2)=%.1f' % (
    w_up_b, w_dn_b, w_up_s, w_dn_s, math.hypot(8.5, 5.5)))

# ---------- 场景2 平行河 ----------
print()
print('[场景2] 主河 + 平行A y44 gap9(和0.5边缘) + 平行B y50 gap3(和≈0.5应融合)')
P1=np.zeros((ROWS,COLS)); P2=np.zeros((ROWS,COLS))
stamp(line_samples(150,44,350,44), 5.0, P1)
stamp(line_samples(150,50,350,50), 5.0, P2)
for tag, op in (('BASE', lambda a,b: np.maximum(a,b)), ('SUM', lambda a,b: a+b)):
    m = op(op(A.copy(), P1), P2)
    t, b = edges(m)
    d2t = np.abs(np.diff(np.diff(t)))
    cols = [int(x)+2 for x in np.nonzero(d2t >= 3)[0]]
    print('[%s] 顶尖点%d 列%s | 段150-350: A融合 %s | B融合 %s' % (
        tag, len(cols), cols[:6],
        '是' if np.all(np.isfinite(t[150:351])) else '否',
        '是' if np.all(np.isfinite(t[150:351])) else '否'))
    if tag == 'SUM':
        # B融合后顶边=平行河B帽? 打印中段几列
        print('  [SUM 顶边 cols180-200]:', ' '.join('%d'%x for x in t[180:201]))

# ---------- 尺度研究 ----------
print()
print('[尺度研究] R主∈{4,16} SUM 的尖点与d2 (交叉角应随半径比稳定)')
for rm, r1, r2 in ((4.0,2.5,2.0), (16.0,10.0,8.0)):
    As=np.zeros((ROWS,COLS)); S1=np.zeros((ROWS,COLS)); S2=np.zeros((ROWS,COLS))
    stamp(line_samples(120,60,460,60), rm, As)
    stamp(line_samples(280,6,388,60), r1, S1)
    stamp(line_samples(380,120,410,60), r2, S2)
    for tag, m in (('BASE', np.maximum(np.maximum(As,S1),S2)), ('SUM', As+S1+S2)):
        t, b = edges(m)
        d2 = np.abs(np.diff(np.diff(t)))
        cols = [int(x)+2 for x in np.nonzero(d2 >= 3)[0]]
        print('R%g %s: 顶尖点%d 列%s d2=%.1f' % (rm, tag, len(cols), cols[:6], float(np.nanmax(d2))))