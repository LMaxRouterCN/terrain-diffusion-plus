# -*- coding: utf-8 -*-
# bump-v34-provider.py - v34 盘格式缓存身份五处补丁(ALGO/FMT/构造两处/diskPath)。
# 原因: 五处的锚与新文本涉及超长单行(700-3400字符), cmd通道对超长行不稳(轮210崩塌实录),
#      改走进程内短锚点替换, 承接 v33 fix-patch4 系列模式。
# 护栏: ①逐编辑校验命中数(algo/fmt/path 各1, ctor 恰2), 任一失配立即中止不写文件
#      ②改前备份 .bak-20261217 ③newline='' 读写, \r\n 原样保留。

import io
import shutil
import sys

PATH = (r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\common\src\main\java"
        r"\com\github\xandergos\terraindiffusionmc\hydrology\HydrologyProvider.java")

with io.open(PATH, "r", encoding="utf-8", newline="") as f:
    src = f.read()

v34_algo = ("ALGORITHM_VERSION = 34; // [v34-centerline-spline 2026-12-17] "
            "centreline spline joins the cache identity; identical inputs give "
            "different geometry, so per the v23 errata rule the version bumps and "
            "old tiles regenerate. ")
algo_old = "ALGORITHM_VERSION = 33; // [v33-tangent-smooth"
algo_new = v34_algo + "// [v33-tangent-smooth"

fmt_old = "DISK_FORMAT_VERSION = 9; // [v33]"
fmt_new = ("DISK_FORMAT_VERSION = 10; // [v34] identity block grows by the "
           "centreline-spline ccs float // [v33]")

ctor_old = ("TerrainDiffusionConfig.riverTangentSmoothFootprintWidths()); "
            "// [v22] K + [v24] G + [v28] meander law + [v33] ts in the key")
ctor_new = ("TerrainDiffusionConfig.riverTangentSmoothFootprintWidths(), "
            "TerrainDiffusionConfig.riverCenterlineSplineCutoffWidths()); "
            "// [v22] K + [v24] G + [v28] meander law + [v33] ts + [v34] ccs in the key")

path_old = ('+ "-ts" + key.tangentSmoothFootprintWidths) '
            "// [v28] meander law + [v33] ts part of the on-disk cache identity")
path_new = ('+ "-ts" + key.tangentSmoothFootprintWidths + "-ccs" '
            "+ key.centerlineSplineCutoffWidths) "
            "// [v28] meander law + [v33] ts + [v34] ccs part of the on-disk cache identity")

edits = [("algo", algo_old, algo_new, 1),
         ("fmt", fmt_old, fmt_new, 1),
         ("ctor", ctor_old, ctor_new, 2),
         ("path", path_old, path_new, 1)]

for name, old, new, expect in edits:
    found = src.count(old)
    if found != expect:
        print("[FAIL] %s: expect %d, found %d - abort, file untouched" % (name, expect, found))
        sys.exit(1)

shutil.copyfile(PATH, PATH + ".bak-20261217")
for name, old, new, expect in edits:
    src = src.replace(old, new)
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(src)
print("[ok] " + ", ".join(name for name, _, _, _ in edits))