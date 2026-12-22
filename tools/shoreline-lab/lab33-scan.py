# -*- coding: utf-8 -*-
# lab33-scan.py (2026-12-17): 盘普查 — 当时 exec 通道 WinError2 阵亡(根因: max 更新 pwsh
# 的中间态踩空, 当日已修), 改道 os.walk 递归列 k30 根下全部 .tdh: 按版本目录分组,
# 打印 相对路径 / 大小 / 修改时间; 头长反推 = size - 8N(数据体固定长, lab29 断言链
# 实证 总长=headlen+8N), 核对 v34 应=117B(fmt10, +1float ccs) → 总长应 33554549.
# 真实段名为 lab31 加 v34 对照条目供料(禁止瞎猜路径).
import os, time
from collections import defaultdict

ROOT = r'E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\terrain-diffusion-cache\hydrology\k30'
N8 = 8 * 2048 * 2048   # 数据体固定长(lab29 断言 总长=headlen+8N, v29-v33 实证)

groups = defaultdict(list)
for dirpath, _, filenames in os.walk(ROOT):
    for fn in filenames:
        if fn.lower().endswith('.tdh'):
            p = os.path.join(dirpath, fn)
            st = os.stat(p)
            rel = os.path.relpath(p, ROOT)
            groups[rel.split(os.sep)[0]].append((rel, st.st_size, st.st_mtime))

total = sum(len(v) for v in groups.values())
print('k30 根 .tdh 总数 %d, 版本组 %d 个' % (total, len(groups)))
for ver in sorted(groups, reverse=True):   # 新版本组优先打印, 防大输出回执截断丢关键数据(轮270教训)
    if ver not in ('v32', 'v33', 'v34'):
        continue   # 轮271教训: 全量776盘清单超API渠道单次字符限被截断, 只打印目标版本组
    items = sorted(groups[ver])
    print('\n=== %s: %d 盘 ===' % (ver, len(items)))
    for rel, sz, mt in items:
        print('  头=%-4d %9dB  %s  %s' % (sz - N8, sz,
              time.strftime('%m-%d %H:%M', time.localtime(mt)), rel))