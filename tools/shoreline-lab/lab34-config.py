# -*- coding: utf-8 -*-
# lab34-config.py (2026-12-17): config 自播种验证(只读) — 当时 exec 阵亡改道 python
# (根因 pwsh 更新中间态, 已修). 探测候选: 实例隔离 config 与 .minecraft 根 config,
# walk 筛文件名含 terrain/diffusion 的文件全文打印; 验证点: v34 新参数(ccs, 对应盘
# 段名 -ccs3.5)是否落盘 + 铁律 K=30/G=5/namespace=k30 是否保持; 未命中时列顶层清单
# 兜底(modid 命名未知时人工挑).
import os

CANDS = [
    r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\config',
    r'E:\MC\.minecraft\config',
]

for base in CANDS:
    print('### %s (存在=%s)' % (base, os.path.isdir(base)))
    if not os.path.isdir(base):
        continue
    n = 0
    for dirpath, _, filenames in os.walk(base):
        for fn in filenames:
            low = fn.lower()
            if 'terrain' in low or 'diffusion' in low:
                p = os.path.join(dirpath, fn)
                n += 1
                print('--- %s (%dB) ---' % (p, os.path.getsize(p)))
                with open(p, encoding='utf-8', errors='replace') as f:
                    print(f.read())
    if n == 0:
        print('  (未命中 terrain/diffusion 文件, 顶层清单兜底:)')
        for fn in os.listdir(base):
            print('   ', fn)