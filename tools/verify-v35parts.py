# -*- coding: utf-8 -*-
"""verify-v35parts.py - v35 三段脚本: 验证 + 修复 + 拼合 + 编译门禁 (全绿才拼合)"""
import sys
from pathlib import Path

R = Path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork")
T = R / "tools"

# ---- 0. 文件存在性 (轮320 exec 回执无输出, p2 从未验证过) ----
parts = {}
for name in ("v35p1.py", "v35p2.py", "v35p3.py"):
    p = T / name
    if not p.exists():
        print("FATAL: %s missing - that exec block never ran" % name)
        sys.exit(1)
    parts[name] = p.read_text(encoding="utf-8")
    print("ok  %-9s %6d chars" % (name, len(parts[name])))

p1, p2, p3 = parts["v35p1.py"], parts["v35p2.py"], parts["v35p3.py"]

# ---- 1. computeDominantUpstream 判读数据 (FRN-2 新调用的签名依据) ----
frn = (R / "common/src/main/java/com/github/xandergos/terraindiffusionmc/hydrology/FluvialRiverNetwork.java").read_bytes().decode("utf-8")
print("--- computeDominantUpstream in FRN ---")
for i, line in enumerate(frn.split("\r\n"), 1):
    if "computeDominantUpstream" in line:
        print("%5d: %s" % (i, line.strip()))

# ---- 2. p3 CRLF 断言行修复 (双反斜杠 -> 单反斜杠) ----
CRLF_BAD = 'assert text.count("\\\\n") == text.count("\\\\r\\\\n"), "%s: bare LF after patches" % key'
CRLF_GOOD = 'assert text.count("\\n") == text.count("\\r\\n"), "%s: bare LF after patches" % key'
if CRLF_BAD in p3:
    p3 = p3.replace(CRLF_BAD, CRLF_GOOD)
    with open(T / "v35p3.py", "w", encoding="utf-8", newline="\r\n") as f:
        f.write(p3)
    print("ok  p3 CRLF assertion line FIXED (double -> single backslash)")
elif CRLF_GOOD in p3:
    print("ok  p3 CRLF assertion line already correct")
else:
    for line in p3.split("\n"):
        if "bare LF after patches" in line:
            print("FATAL p3 CRLF line actual: %r" % line)
    sys.exit(1)

# ---- 3. 16 针探针 ----
probes = []
def probe(label, text, needle):
    probes.append((label, needle in text))

# p1 x3
probe("p1-patchfn", p1, "def patch(key, old, new, desc, expect=1):")
probe("p1-crlf", p1, 'return s.replace("\\n", "\\r\\n")')
probe("p1-half", p1, "    float halfBaselineM = 0.5f * TerrainDiffusionConfig.riverReachSlopeBaselineM();")
# p2 x7
probe("p2-sig44", p2, " " * 44 + "int[] order, int orderSize, boolean[] visible, float[] lake,")
probe("p2-fstail", p2, "int height, int width, float pixelSizeM, float freeboardScale) {")
probe("p2-fb12", p2, "            float freeboard = freeboardScale > 0.0f")
probe("p2-fb20", p2, "                    ? Math.max(FREEBOARD_MIN_M, FREEBOARD_DEPTH_FRACTION * depth[idx])")
probe("p2-cd41", p2, " " * 41 + "float[] accumulation, int[] channelCells, float[] radius, float[] boost,")
probe("p2-rs16", p2, "                    stepCap, halfBaselineM, width, pixelSizeM);")
probe("p2-cal12", p2, "            slopes[position] = reachSlope(profile, idx, downstream, dominantUpstream, visible, lake,")
# p3 x6
probe("p3-tq8", p3, "        // pass. (v35 removes the v33 tangent-smoothing pass entirely; this re-derivation is")
probe("p3-brk8", p3, 'assert t[k + 1:k + 5] == "\\r\\n\\r\\n", "FRN-8: unexpected layout after method close: %r" % t[k + 1:k + 9]')
probe("p3-cfg1", p3, "    private static final float DEFAULT_RIVER_REACH_SLOPE_BASELINE_M = 2000.0f;")
probe("p3-hp4", p3, "TerrainDiffusionConfig.riverReachSlopeBaselineM(), TerrainDiffusionConfig.riverCenterlineSplineCutoffWidths()); // [v22] K + [v24] G + [v28] meander law + [v34] ccs + [v35] rb in the key")
probe("p3-psq", p3, '("PROPS", "reach_slope_baseline_m=2000.0", 1),')
probe("p3-crlf", p3, CRLF_GOOD)

fails = [label for label, ok in probes if not ok]
for label, ok in probes:
    print("%s %s" % ("PASS" if ok else "FAIL", label))
print("PROBES: %d/%d PASS" % (len(probes) - len(fails), len(probes)))
if fails:
    print("FATAL: probe failures - no merge, no compile")
    sys.exit(1)

# ---- 4. 拼合 + 编译 (全 PASS 才到这) ----
combined = p1 + p2 + p3
target = T / "insert-reach-v35.py"
with open(target, "w", encoding="utf-8", newline="\r\n") as f:
    f.write(combined)
import py_compile
try:
    py_compile.compile(str(target), doraise=True)
    print("PY_COMPILE OK: insert-reach-v35.py (%d chars)" % len(combined))
except py_compile.PyCompileError as e:
    print("FATAL py_compile: %s" % e)
    sys.exit(1)
print("ALL GREEN - surgery script assembled and compiled")