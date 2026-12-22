# -*- coding: utf-8 -*-
# cmp-v32v33.py (2026-12-16): v32 vs v33 同tile(-1_2)盘对比 + v32四站角点基线复测。
# 背景: v33切向场平滑上线后max游戏内过目"一点效果没有", lab26角点 S-x5165 12->10 基本未降。
# 目的: 三分支判别 — A)两代mask位级一致=平滑no-op(实现bug, 查代码) B)差异小=力度不足(调footprint_widths) C)差异可观但角点不动=角点另有来源(根因重估)。
# 方法: glob各代-1_2.tdh(零猜测路径段, 全路径打印顺便看v33的ts段名), 头长=总长-8N反推(同lab26 read_any, 天然格式无关),
#       mask/elev/ws逐数组diff计数; 再exec一份盘过滤'v33'换'v32'的lab26源码(检测逻辑零改动)出v32四站角点基线。
import numpy as np, struct, os, glob

CACHE = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
N = 2048 * 2048

def find_tdh(ver):
    # 在 {ver} 目录下递归找 -1_2.tdh; 应恰有1个(参数段唯一), 否则列出并中止
    hits = [p for p in glob.glob(os.path.join(CACHE, ver, '**', '*.tdh'), recursive=True)
            if os.path.basename(p) == '-1_2.tdh']
    assert len(hits) == 1, '%s 下 -1_2.tdh 应恰1个, 实得 %d: %s' % (ver, len(hits), hits)
    return hits[0]

def read_all(path):
    # 体=elev(2N)+biomes(2N)+mask(N)+ws(2N), 头长=总长-8N; 头内[4:8]=fmt, [8:12]=algo(若algo打印离谱说明偏移猜错, 仅参考)
    sz = os.path.getsize(path)
    hlen = sz - 8 * N
    with open(path, 'rb') as f:
        h = f.read(hlen)
        fmt, = struct.unpack('>i', h[4:8])
        algo, = struct.unpack('>i', h[8:12])
        f.seek(hlen);         elev = np.fromfile(f, '>i2', N)
        f.seek(hlen + 4 * N); mask = np.fromfile(f, np.uint8, N)
        f.seek(hlen + 5 * N); ws   = np.fromfile(f, '>i2', N)
    print('%s\n  size=%d hlen=%d fmt=%d algo=%d' % (path, sz, hlen, fmt, algo))
    return elev, mask, ws

p32, p33 = find_tdh('v32'), find_tdh('v33')
e2, m2, w2 = read_all(p32)
e3, m3, w3 = read_all(p33)

# v32/v33同种子同参数同管线, 唯一差异=smoothTangentField, 全部diff归因于它
print('\n===== 两代diff =====')
for name, x, y in (('mask', m2, m3), ('elev', e2, e3), ('ws', w2, w3)):
    d = int(np.count_nonzero(x != y))
    print('%-4s 差异像素=%d (%.5f%%)' % (name, d, 100.0 * d / N))

# v32四站角点基线: exec补丁版lab26 — 只换盘过滤字面量'v33'->'v32', 检测逻辑零改动
print('\n===== v32 基线角点(lab26逻辑原样, 盘过滤指向v32) =====')
lab26_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lab26-shape.py')
src = open(lab26_path, encoding='utf-8').read().replace("'v33'", "'v32'")
exec(compile(src, 'lab26-shape-v32', 'exec'))