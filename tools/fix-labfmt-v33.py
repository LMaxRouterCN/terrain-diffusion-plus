# -*- coding: utf-8 -*-
# fix-labfmt-v33.py - shoreline-lab 四处单行手术, 迎接 v33 盘(DFV9 头113B / ALGO33 目录)。
# 方法论: 记忆103 稳妥件 = 单行精确锚点 plain String.Replace + count 断言, 不碰正则;
#         count!=1 即 abort, 磁盘零变化(记忆120: WriteAllText 前中止 = 零半写态)。
# 改动清单(共4处):
#   lab26 L21: 盘过滤器 v32 -> v33 (其 hlen 由 getsize-8N 反推, 天然格式无关, 无需改)
#   lab29 L32 / lab30 L24 / lab31 L27: headlen 分支加 fmt>=9 -> 113B (DFV9 = 109 + 1float ts段)
# 不改: v33 路径常量(lab30 V33/lab31 V33)推迟到盘落盘后按实际目录名写, ts段格式零猜测。

import io, sys

BASE = r'D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools\shoreline-lab'

def surgery(path, old, new, label):
    # newline='' 保 CRLF 原样往返(记忆109), 替换只动行内子串不触行尾
    with io.open(path, 'r', encoding='utf-8', newline='') as f:
        t = f.read()
    c = t.count(old)
    if c != 1:
        print('[ABORT] %s: count=%d (expect 1), 磁盘零变化' % (label, c))
        sys.exit(1)
    with io.open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(t.replace(old, new))
    print('[ok] %s' % label)

# 1. lab26 盘过滤 v32 -> v33
surgery(BASE + r'\lab26-shape.py',
        "(os.sep + 'v32' + os.sep)",
        "(os.sep + 'v33' + os.sep)",
        'lab26 L21 filter v32->v33')

# 2-4. headlen 分支三连(同款行, 尾注不同不影响前缀锚点)
for fn in ('lab29-mainband.py', 'lab30-eyes.py', 'lab31-census.py'):
    surgery(BASE + '\\' + fn,
            'headlen = 109 if fmt >= 8 else 77',
            'headlen = 113 if fmt >= 9 else (109 if fmt >= 8 else 77)',
            fn + ' headlen fmt>=9->113')

print('all done')