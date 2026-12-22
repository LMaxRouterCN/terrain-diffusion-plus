# -*- coding: utf-8 -*-
# run-verify-v35.py: verify-v35parts.py 的 GBK 防崩包装器 (2026-12-18 轮331)
# 轮330 verify 第1节打印 FRN 的 computeDominantUpstream 行时 UnicodeEncodeError:
# 系统控制台是 GBK, 编码不了 FRN 源码里的 \xb2 (上标2), 崩在打印上, 第2节
# (p3 CRLF 断言修复) 起全部没跑. 本包装器: stdout errors=replace (不可编码
# 字符替换为 ?), 先输出 FRN 行尾体检 (裸 LF 数 - 手术 load() 门禁要求 0;
# 是否含 \xb2; 最长行长度 - 裁决轮330 报错位置 7843 到底是真实超长行还是
# 行尾混乱导致的粘连), 再以 __main__ 身份完整执行 verify.
import sys
sys.stdout.reconfigure(errors="replace")  # GBK 编码不了的字符替换为 ? 而不是崩溃
from pathlib import Path

FRN = Path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\common\src\main\java\com\github\xandergos\terraindiffusionmc\hydrology\FluvialRiverNetwork.java")
raw = FRN.read_bytes().decode("utf-8")
lines = raw.replace("\r\n", "\n").split("\n")
print("--- FRN 行尾体检 ---")
print("bare LF lines: %d (surgery load() gate requires 0)" % (raw.count("\n") - raw.count("\r\n")))
print("contains U+00B2: %s" % ("\xb2" in raw))
print("max line length: %d, total lines: %d" % (max(len(x) for x in lines), len(lines)))

import runpy
print("--- runpy: verify-v35parts.py ---")
runpy.run_path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools\verify-v35parts.py", run_name="__main__")