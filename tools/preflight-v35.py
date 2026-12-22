# -*- coding: utf-8 -*-
# preflight-v35.py: v35 手术全场锚点预检 (2026-12-18 轮335)
# 目的: 手术跑前把 4 个文件的全部旧锚点命中数一次曝光 (手术自身 assert 是
#       最终门禁, 这里提前排雷+行号定位). 两个关键未知数:
#   ① smoothTangentField 总数: FRN-8 前置要求 FRN-1 删调用后余 2, 即现在须=3
#      (调用+javadoc提及+定义); 若=2 则 javadoc 没提自己, 前置要改.
#   ② FRN-7a 旧锚 "km2": FRN 实锤含 U+00B2(上标2), 若标定 javadoc 实际是
#      "km2" 而 p2 锚是 ASCII, 7a 必炸, 需先修 v35p2.py.
from pathlib import Path

ROOT = Path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork")
SRC = ROOT / "common" / "src" / "main" / "java" / "com" / "github" / "xandergos" / "terraindiffusionmc"
FILES = {
    "FRN": SRC / "hydrology" / "FluvialRiverNetwork.java",
    "CFG": SRC / "config" / "TerrainDiffusionConfig.java",
    "HP": SRC / "hydrology" / "HydrologyProvider.java",
    "PROPS": ROOT / "common" / "src" / "main" / "resources" / "terrain-diffusion-mc.properties",
}
texts = {}
for k, p in FILES.items():
    raw = p.read_bytes().decode("utf-8")
    bare = raw.count("\n") - raw.count("\r\n")
    print("load %-5s %7d chars bare_lf=%d" % (k, len(raw), bare))
    texts[k] = raw

# (file, needle, expected, desc)
CHECKS = [
    ("FRN", "smoothTangentField", 3, "FRN-8 pre: total (call+javadoc+def), after FRN-1 must be 2"),
    ("FRN", "long t4c = System.nanoTime();", 1, "FRN-1 old: t4c line"),
    ("FRN", "smoothTangentField(geometry, downstream, accumulation, visible, channelCells,", 1, "FRN-1 old: ts call"),
    ("FRN", "float[] depth = channelDepths(valleyReference, downstream, accumulation, channelCells, shape.radius,", 1, "FRN-2 old: depth call"),
    ("FRN", "so river.tangent_smooth_footprint_widths defaults to 0 from v34.", 1, "FRN-10 old: spline comment tail"),
    ("FRN", "the carver consumes it directly.", 1, "FRN-9 old: RiverTopology comment"),
    ("FRN", "so the longitudinal profile is continuous before it is snapped to blocks. Lake cells keep", 1, "FRN-4a old: javadoc tail"),
    ("FRN", "int[] order, int orderSize, boolean[] visible, float[] lake,", 1, "FRN-4b old: signature continuation"),
    ("FRN", "float centreDepthM = depth[idx];", 1, "FRN-4c old: freeboard"),
    ("FRN", "boost) and the carver's copy (with both). This is the single source of truth.", 1, "FRN-5a old: javadoc tail"),
    ("FRN", "private static float[] channelDepths(float[] surface, int[] downstream, float[] accumulation,", 1, "FRN-5b old: signature"),
    ("FRN", "private static float channelSlope(float[] surface, int idx, int down, int width, float pixelSizeM) {", 1, "FRN-6 old: channelSlope signature"),
    ("FRN", "private static void logChannelCalibration(int j0, int i0, int[] channelCells, float[] accumulation,", 1, "FRN-7b old: signature"),
    ("FRN", "slopes[position] = channelSlope(reference, idx, downstream[idx], width, pixelSizeM);", 1, "FRN-7c old: slope call"),
    ("CFG", "DEFAULT_RIVER_TANGENT_SMOOTH_FOOTPRINT_WIDTHS = 0.0f;", 1, "CFG-1 old: constant"),
    ("CFG", "public static float riverTangentSmoothFootprintWidths() {", 1, "CFG-2 old: getter"),
    ("HP", "ALGORITHM_VERSION = 34;", 1, "HP-1 old"),
    ("HP", "DISK_FORMAT_VERSION = 10;", 1, "HP-2 old"),
    ("HP", "float tangentSmoothFootprintWidths, float centerlineSplineCutoffWidths) {}", 1, "HP-3 old: TileKey field"),
    ("HP", "TerrainDiffusionConfig.riverTangentSmoothFootprintWidths(), TerrainDiffusionConfig.riverCenterlineSplineCutoffWidths());", 2, "HP-4/5 old: ctor x2"),
    ("HP", "in.readFloat() != key.tangentSmoothFootprintWidths", 1, "HP-6a old: disk read"),
    ("HP", "cache identity parts + [v31] three freedoms + [v33] ts + [v34] ccs", 1, "HP-6b old: comment"),
    ("HP", "out.writeFloat(key.tangentSmoothFootprintWidths); // [v33-tangent-smooth] cache identity part", 1, "HP-7 old: disk write"),
    ("HP", '"-ts" + key.tangentSmoothFootprintWidths + "-ccs"', 1, "HP-8a old: path segment"),
    ("HP", "// [v28] meander law + [v33] ts + [v34] ccs part of the on-disk cache identity", 1, "HP-8b old: path comment"),
    ("PROPS", "river.tangent_smooth_footprint_widths=0.0", 1, "PROPS old: ts key"),
]

bad = 0
for key, needle, expect, desc in CHECKS:
    c = texts[key].count(needle)
    ok = c == expect
    if not ok:
        bad += 1
    print("%s %-5s count=%d expect=%d  %s" % ("PASS" if ok else "FAIL", key, c, expect, desc))

# 未知数②: km2 (ASCII) vs km2 (上标) — 两者应恰好其一=1
c_ascii = texts["FRN"].count("flow (accumulation km2), slope")
c_sup = texts["FRN"].count("flow (accumulation km\xb2), slope")
print("km2-variant: ascii=%d superscript=%d (p2 FRN-7a anchor uses ascii; exactly one must be 1)" % (c_ascii, c_sup))
if c_ascii != 1 or c_sup != 0:
    bad += 1
    print("FAIL km2-variant: v35p2.py FRN-7a old anchor needs fixing to match the file")

# 未知数①: smoothTangentField 各处行号+内容
frn = texts["FRN"].replace("\r\n", "\n")
for i, ln in enumerate(frn.split("\n"), 1):
    if "smoothTangentField" in ln:
        print("ts@L%d: %s" % (i, ln.strip()[:90]))

# 残留面信息量: 各文件剩余 tangent 词根 (须全部落在被 patch 块内, 手术残留断言兜底)
print("info: CFG 'angent'=%d, HP 'angentSmoothFootprintWidths'=%d, PROPS 'angent'=%d, FRN 'angent'=%d" % (
    texts["CFG"].count("angent"), texts["HP"].count("angentSmoothFootprintWidths"),
    texts["PROPS"].count("angent"), texts["FRN"].count("angent")))

print("PREFLIGHT: %s (%d mismatches)" % ("ALL GREEN" if bad == 0 else "BLOCKED - fix before surgery", bad))