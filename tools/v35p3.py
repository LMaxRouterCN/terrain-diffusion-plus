# ===== FRN-10: v34 样条注释 ts 句改写 (ts 方法删除前, 引用唯一时点) =====
patch("FRN", """        // Runs after the 3-pass kernel and before C2, whose Hermite replays then read a
        // smooth centreline. Tangents are re-derived from the smoothed positions inside the
        // pass, so river.tangent_smooth_footprint_widths defaults to 0 from v34.
""", """        // Runs after the 3-pass kernel and before C2, whose Hermite replays then read a
        // smooth centreline. Tangents are re-derived from the smoothed positions inside the
        // pass. (v35 removes the v33 tangent-smoothing pass entirely; this re-derivation is
        // the sole tangent source from C2's replays onward.)
""", "FRN-10 spline comment: ts mention rewritten")

# ===== FRN-9: RiverTopology 注释区坡度语义补充 =====
patch("FRN", """        // [river-redo] channelDepth: per-cell centre depth in metres, computed once in
        // channelDepths (confined width / widthDepthRatio, times the confinement boost) and
        // max-merged at stamp time exactly like channelRadius; the carver consumes it directly.
""", """        // [river-redo] channelDepth: per-cell centre depth in metres, computed once in
        // channelDepths (confined width / widthDepthRatio, times the confinement boost) and
        // max-merged at stamp time exactly like channelRadius; the carver consumes it directly.
        // [v35-profile-first] the slope inside is the reach baseline (see channelDepths).
""", "FRN-9 RiverTopology comment: slope semantics")

# ===== FRN-8: ts 方法 + javadoc 整体删除 (brace-match) =====
assert texts["FRN"].count("smoothTangentField") == 1, "FRN-8 precondition: ts occurrences != 1 (call already removed by FRN-1, method def remains)"
t = texts["FRN"]
sig = "    private static void smoothTangentField("
j = t.find(sig)
assert j > 0, "FRN-8: ts signature not found"
jd = t.rfind("    /**", 0, j)
assert jd > 0, "FRN-8: ts javadoc start not found"
k = t.find("{", j)
assert k > 0
depth = 0
while k < len(t):
    ch = t[k]
    if ch == "{":
        depth += 1
    elif ch == "}":
        depth -= 1
        if depth == 0:
            break
    k += 1
assert depth == 0 and t[k] == "}", "FRN-8: brace match failed"
assert t[k + 1:k + 5] == "\r\n\r\n", "FRN-8: unexpected layout after method close: %r" % t[k + 1:k + 9]
assert t.count("*/", jd, k) == 1, "FRN-8: more than one javadoc close in range"
texts["FRN"] = t[:jd] + t[k + 5:]
log.append("  ok  FRN   FRN-8 ts method + javadoc removed (brace-matched)")

# ===== CFG-1: 常量替换 (ts 默认 -> reach baseline 默认) =====
patch("CFG", """    /** [v33] Fallback for river.tangent_smooth_footprint_widths: tangent smoothing window in display footprints; 0 disables the pass (v32 stamping). [v34] default 0.0: the centreline spline pass re-derives tangents from smoothed positions, so the v33 tangent smoothing is opt-in. */
    private static final float DEFAULT_RIVER_TANGENT_SMOOTH_FOOTPRINT_WIDTHS = 0.0f;
""", """    /** [v35-profile-first 2026-12-18] Fallback for river.reach_slope_baseline_m: the metres baseline the reach slope walks both ways along the trunk chain (half each side, halo step-capped). Replaces the v33 smoothing default (that pass is removed in v35); the slot's config key, TileKey field and disk path segment change with it. */
    private static final float DEFAULT_RIVER_REACH_SLOPE_BASELINE_M = 2000.0f;
""", "CFG-1 constant: ts default -> reach baseline")

# ===== CFG-2: getter 替换 =====
patch("CFG", """    /** [v33] Footprint-scale tangent smoothing window in display radii; 0 disables the pass (v32 stamping). */
    public static float riverTangentSmoothFootprintWidths() {
        return readFloatInRange("river.tangent_smooth_footprint_widths",
                DEFAULT_RIVER_TANGENT_SMOOTH_FOOTPRINT_WIDTHS, 0.0f, 8.0f);
    }
""", """    /** [v35-profile-first] Reach-baseline slope window in metres (halved per side at the call site); the walk is capped by the halo step budget, so a baseline wider than the halo degrades gracefully. */
    public static float riverReachSlopeBaselineM() {
        return readFloatInRange("river.reach_slope_baseline_m",
                DEFAULT_RIVER_REACH_SLOPE_BASELINE_M, 50.0f, 100_000.0f);
    }
""", "CFG-2 getter: riverReachSlopeBaselineM")

# ===== HP-1: ALGORITHM_VERSION 34 -> 35 =====
patch("HP", """ALGORITHM_VERSION = 34; // [v34-centerline-spline 2026-12-17] centreline spline joins the cache identity; identical""", """ALGORITHM_VERSION = 35; // [v35-profile-first 2026-12-18] reach-baseline slope + two-pass profile (the v33 smoothing pass removed) joins the cache identity; identical inputs give different geometry, so per the v23 errata rule the version bumps and old tiles regenerate. // [v34-centerline-spline 2026-12-17] centreline spline joins the cache identity; identical""", "HP-1 ALGORITHM_VERSION 35")

# ===== HP-2: DISK_FORMAT_VERSION 10 -> 11 =====
patch("HP", """DISK_FORMAT_VERSION = 10; // [v34] identity block grows by the centreline-spline ccs float""", """DISK_FORMAT_VERSION = 11; // [v35] the ts float slot becomes the reach-slope-baseline rb float // [v34] identity block grows by the centreline-spline ccs float""", "HP-2 DISK_FORMAT_VERSION 11")

# ===== HP-3: TileKey 字段 ts -> rb =====
patch("HP", """float tangentSmoothFootprintWidths, float centerlineSplineCutoffWidths) {} // [v22] K + [v24] G + [v28] meander law + [v33] ts + [v34] ccs fields are part of the cache identity""", """float reachSlopeBaselineM, float centerlineSplineCutoffWidths) {} // [v22] K + [v24] G + [v28] meander law + [v34] ccs + [v35] rb (replacing the v33 ts) fields are part of the cache identity""", "HP-3 TileKey field: ts -> rb")

# ===== HP-4/5: 两处构造调用 (expect=2) =====
patch("HP", """TerrainDiffusionConfig.riverTangentSmoothFootprintWidths(), TerrainDiffusionConfig.riverCenterlineSplineCutoffWidths()); // [v22] K + [v24] G + [v28] meander law + [v33] ts + [v34] ccs in the key""", """TerrainDiffusionConfig.riverReachSlopeBaselineM(), TerrainDiffusionConfig.riverCenterlineSplineCutoffWidths()); // [v22] K + [v24] G + [v28] meander law + [v34] ccs + [v35] rb in the key""", "HP-4/5 TileKey ctor x2: rb in", expect=2)

# ===== HP-6: 盘读校验 =====
patch("HP", """|| in.readFloat() != key.tangentSmoothFootprintWidths""", """|| in.readFloat() != key.reachSlopeBaselineM""", "HP-6a disk read: rb")

patch("HP", """cache identity parts + [v31] three freedoms + [v33] ts + [v34] ccs""", """cache identity parts + [v31] three freedoms + [v34] ccs + [v35] rb""", "HP-6b read comment")

# ===== HP-7: 盘写 =====
patch("HP", """out.writeFloat(key.tangentSmoothFootprintWidths); // [v33-tangent-smooth] cache identity part""", """out.writeFloat(key.reachSlopeBaselineM); // [v35-profile-first] cache identity part (same slot the v33 ts float held)""", "HP-7 disk write: rb")

# ===== HP-8: 盘路径段 -ts -> -rb =====
patch("HP", """\"-ts\" + key.tangentSmoothFootprintWidths + \"-ccs\"""", """\"-rb\" + key.reachSlopeBaselineM + \"-ccs\"""", "HP-8a path segment -ts -> -rb")

patch("HP", """// [v28] meander law + [v33] ts + [v34] ccs part of the on-disk cache identity""", """// [v28] meander law + [v34] ccs + [v35] rb part of the on-disk cache identity""", "HP-8b path comment")

# ===== PROPS: ts 两行 -> reach 两行 =====
patch("PROPS", """# [v33] Tangent smoothing window in display footprints; 0 disables the pass.
river.tangent_smooth_footprint_widths=0.0
""", """# [v35] Reach-baseline slope window in metres; the slope walks half of it each way along the trunk chain.
river.reach_slope_baseline_m=2000.0
""", "PROPS key: ts -> reach baseline")

# ===== 全局残留断言 =====
checks = [
    ("FRN", "smoothTangentField", 0), ("FRN", "tangent_smooth", 0),
    ("FRN", "channelSlope", 0), ("FRN", "t4c", 0),
    ("FRN", "reachSlope", 5), ("FRN", "stepDistanceM", 3),
    ("FRN", "freeboardScale", 5), ("FRN", "tangentSmooth", 0), ("FRN", "TangentSmooth", 0),
    ("CFG", "angent", 0), ("CFG", "riverReachSlopeBaselineM", 1),
    ("HP", "tangentSmoothFootprintWidths", 0), ("HP", "TangentSmoothFootprintWidths", 0),
    ("HP", "reachSlopeBaselineM", 4),
    ("PROPS", "tangent", 0), ("PROPS", "reach_slope_baseline_m=2000.0", 1),
]
for key, needle, expected in checks:
    c = texts[key].count(needle)
    assert c == expected, "RESIDUE FAIL %s: '%s' count %d (expected %d)" % (key, needle, c, expected)
    log.append("  ok  %-5s residue '%s' count=%d" % (key, needle, c))

# ===== CRLF 保真复核 =====
for key, text in texts.items():
    assert text.count("\n") == text.count("\r\n"), "%s: bare LF after patches" % key
log.append("  ok  CRLF integrity verified on all 4 files")

# ===== 全绿 -> 备份 + 落盘 =====
backup = ROOT / "tools" / "backup-v35-src"
backup.mkdir(parents=True, exist_ok=True)
for key, path in FILES.items():
    (backup / path.name).write_bytes(path.read_bytes())
    path.write_bytes(texts[key].encode("utf-8"))
    log.append("  ok  %-5s written %d bytes (backup in tools/backup-v35-src)" % (key, len(texts[key].encode("utf-8"))))

print("v35 surgical patch: ALL GREEN, %d ops" % len(log))
for line in log:
    print(line)