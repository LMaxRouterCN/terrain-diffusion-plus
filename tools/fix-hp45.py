# -*- coding: utf-8 -*-
# fix-hp45.py: HP-4/5 手术锚落地修正 (2026-12-18 轮339)
# 轮338 手术在 HP-4/5 锚 fail-safe 拦停: 0 hits (expect=2), git diff 证实
# Java 零落盘. 预检 needle 只截到 ');' (count=2 PASS), 手术锚额外带了凭记忆
# 写的行尾注释 '// [v22] K + ... in the key', 与 HP.java 两处 TileKey 构造
# 调用行的真实注释不符. 本脚本从 HP.java 提取两行真实全文, 机械推导新文本
# (getter 换名 + 注释标签手术: 去 [v33] ts, 补 [v35] rb), 修 v35p3.py 的
# HP-4/5 patch 新旧字面量与 verify 的 p3-hp4 探针. 全程断言, 不动任何行尾.
import sys
from pathlib import Path

T = Path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\tools")
HP = Path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork\common\src\main\java\com\github\xandergos\terraindiffusionmc\hydrology\HydrologyProvider.java")

PREFIX = "TerrainDiffusionConfig.riverTangentSmoothFootprintWidths(), TerrainDiffusionConfig.riverCenterlineSplineCutoffWidths());"
GUESS_OLD = PREFIX + " // [v22] K + [v24] G + [v28] meander law + [v31] three freedoms + [v33] ts + [v34] ccs in the key"
GUESS_NEW = "TerrainDiffusionConfig.riverReachSlopeBaselineM(), TerrainDiffusionConfig.riverCenterlineSplineCutoffWidths()); // [v22] K + [v24] G + [v28] meander law + [v31] three freedoms + [v34] ccs + [v35] rb in the key"

hp = HP.read_bytes().decode("utf-8")
hits = []
for i, ln in enumerate(hp.replace("\r\n", "\n").split("\n"), 1):
    if PREFIX in ln:
        hits.append((i, ln[ln.index(PREFIX):].rstrip()))
print("HP ctor lines containing ts getter pair: %d" % len(hits))
for i, tail in hits:
    print("  L%-5d %r" % (i, tail))
if len(hits) != 2:
    sys.exit("FATAL: expected 2 ctor lines, found %d - manual read needed" % len(hits))
if hits[0][1] != hits[1][1]:
    sys.exit("FATAL: two ctor line tails differ - single anchor with expect=2 impossible, manual handling")
actual_old = hits[0][1]

# 机械推导新文本: getter 换名; 注释有则去 [v33] ts 标签并补 [v35] rb
comment = actual_old[len(PREFIX):]
new_comment = comment.replace("[v33] ts + ", "")
if comment.strip() and " + [v35] rb" not in new_comment:
    if " in the key" in new_comment:
        new_comment = new_comment.replace(" in the key", " + [v35] rb in the key")
    else:
        sys.exit("FATAL: unrecognized comment form: %r - manual handling" % comment)
actual_new = PREFIX.replace(
    "TerrainDiffusionConfig.riverTangentSmoothFootprintWidths()",
    "TerrainDiffusionConfig.riverReachSlopeBaselineM()") + new_comment
print("actual_old = %r" % actual_old)
print("actual_new = %r" % actual_new)
assert hp.count(actual_old) == 2, "actual_old must hit exactly 2 in HP"
assert "riverTangentSmoothFootprintWidths" not in actual_new

# 修 v35p3.py 的 HP-4/5 patch 字面量 (旧/新)
p3p = T / "v35p3.py"
p3 = p3p.read_bytes().decode("utf-8")
assert p3.count(GUESS_OLD) == 1, "p3 GUESS_OLD count=%d" % p3.count(GUESS_OLD)
assert p3.count(GUESS_NEW) == 1, "p3 GUESS_NEW count=%d" % p3.count(GUESS_NEW)
p3p.write_bytes(p3.replace(GUESS_OLD, actual_old).replace(GUESS_NEW, actual_new).encode("utf-8"))

# 修 verify-v35parts.py 的 p3-hp4 探针
vp = T / "verify-v35parts.py"
v = vp.read_bytes().decode("utf-8")
assert v.count(GUESS_NEW) == 1, "verify GUESS_NEW count=%d" % v.count(GUESS_NEW)
vp.write_bytes(v.replace(GUESS_NEW, actual_new).encode("utf-8"))

# 修后自检
p3b = p3p.read_bytes().decode("utf-8")
vb = vp.read_bytes().decode("utf-8")
assert actual_old in p3b and actual_new in p3b and GUESS_OLD not in p3b and GUESS_NEW not in p3b
assert actual_new in vb and GUESS_NEW not in vb
print("ok  HP-4/5 anchors grounded in actual HP.java text (p3 patch literals + verify probe)")