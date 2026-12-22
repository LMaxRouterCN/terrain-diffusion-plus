#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
insert-reach-v35.py - v35-profile-first 根修外科手术 (2026-12-18)
设计稿: GOAL-PLAN.md 2026-12-18 v35 纵剖面优先根修设计稿
改动面: FRN(10 patch + brace-match 删除) + CFG(2) + HP(8) + PROPS(1).
工艺(承 v33/v34): 锚点 assert 期望命中数 -> CRLF 保真 -> 全绿才落盘
                  -> tools/backup-v35-src 原件备份 -> 落盘后全局残留断言.
失败模式: 任何锚点命中数 != 期望, 或任何全局断言失败 -> 诊断输出, 零落盘.
本文件由 v35p1/v35p2/v35p3 三段拼合, 每段以 # ==== PART N END ==== 收尾.
"""
import sys
from pathlib import Path

ROOT = Path(r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork")
SRC = ROOT / "common" / "src" / "main" / "java" / "com" / "github" / "xandergos" / "terraindiffusionmc"
FILES = {
    "FRN": SRC / "hydrology" / "FluvialRiverNetwork.java",
    "CFG": SRC / "config" / "TerrainDiffusionConfig.java",
    "HP": SRC / "hydrology" / "HydrologyProvider.java",
    "PROPS": ROOT / "common" / "src" / "main" / "resources" / "terrain-diffusion-mc.properties",
}

def crlf(s):
    """锚文本按 \n 书写, 落刀前统一还原 CRLF (工程全 CRLF, 载入断言无裸 LF)."""
    return s.replace("\n", "\r\n")

def load(path):
    text = path.read_bytes().decode("utf-8")
    bare = text.count("\n") - text.count("\r\n")
    assert bare == 0, "%s: %d bare LF lines" % (path.name, bare)
    return text

texts = {k: load(p) for k, p in FILES.items()}
log = []

def patch(key, old, new, desc, expect=1):
    t = texts[key]
    o, n = crlf(old), crlf(new)
    c = t.count(o)
    assert c == expect, "ANCHOR FAIL [%s]: %d hits (expected %d)" % (desc, c, expect)
    texts[key] = t.replace(o, n)
    log.append("  ok  %-5s %s" % (key, desc))

# ===== FRN-1: v33 ts 调用块 + t4c 计时删除 =====
patch("FRN", """        // [v33-tangent-smooth] footprint-scale tangent field smoothing: the display band
        // reads piecewise-constant rational-slope platforms, and platform switches become
        // the corner arcs that intersect into the fan lobes. Runs after C2 (its Hermite
        // replays then get averaged like any other segment) and before stamping reads it.
        smoothTangentField(geometry, downstream, accumulation, visible, channelCells,
                shape.radius, widthExaggeration, n);
        long t4c = System.nanoTime();
""", "", "FRN-1 ts call + t4c removed")

# ===== FRN-2: 管线重排 - 双向走链 + P0/P1 双趟 =====
patch("FRN", """        // [river-redo] single source of truth for channel depth: computed once from the confined
        // radius, discharge, slope and confinement boost; solver and carver both consume it.
        // [v25-slope-source 2026-12-10] depth slope reads the smoothed surface now, matching the
        // two-surface structure solveWaterLevels already uses: the filled face is flat inside
        // valleys, so its downstream difference pinned the slope floor (5e-5) and over-deepened
        // lowland rivers. Widths, meanders and valley scans already ran on valleyReference; this
        // was the last geometry consumer reading the filled face.
        // [长期记忆: 111] 宽深比案:填洼面坡度贴地板是超深根因,详见案卷
        float[] depth = channelDepths(valleyReference, downstream, accumulation, channelCells, shape.radius,
                shape.depthBoost, width, pixelSizeM);
        // [v25-calibration 2026-12-10] depth-chain stats for field calibration (logChannelCalibration).
        logChannelCalibration(j0, i0, channelCells, accumulation, valleyReference, downstream,
                shape.radius, shape.depthBoost, depth, width, pixelSizeM);
        float[] level = solveWaterLevels(surface, valleyReference, downstream, flood.order, flood.orderSize,
                visible, lake, channelCells, shape, depth, height, width, pixelSizeM);
        long t3 = System.nanoTime();
""", """        // [river-redo] single source of truth for channel depth: computed once from the confined
        // radius, discharge, slope and confinement boost; solver and carver both consume it.
        // [v25-slope-source 2026-12-10] depth slope left the filled surface (flat inside
        // valleys, its downstream difference pinned the slope floor and over-deepened lowland
        // rivers) for the smoothed face; [v35-profile-first 2026-12-18] the one-step face
        // difference still pinned the periodic 500-1500 m dead-flat floors, so the slope is a
        // reach baseline along the trunk chain now (river.reach_slope_baseline_m, halo
        // step-capped, both directions - see reachSlope), and depth reads the freeboard-free
        // P0 profile so the level solver no longer feeds its own freeboard (the old
        // depth->level->depth loop; the 2026-12-17 weir case root).
        // [长期记忆: 111] 宽深比案:填洼面坡度贴地板是超深根因,详见案卷
        // [长期记忆: 141] 隔板案:一步差分平段方波深度根因,详见案卷
        int[] dominantUpstream = computeDominantUpstream(downstream, accumulation, visible, channelCells, n);
        int stepCap = (int) Math.floor((TerrainDiffusionConfig.hydrologyAnalysisHalo() - 1) / Math.sqrt(2.0));
        float halfBaselineM = 0.5f * TerrainDiffusionConfig.riverReachSlopeBaselineM();
        // P0: freeboard-free profile the reach-baseline slope is measured on.
        float[] profile0 = solveWaterLevels(surface, valleyReference, downstream, flood.order, flood.orderSize,
                visible, lake, channelCells, shape, null, height, width, pixelSizeM, 0.0f);
        long t2a = System.nanoTime();
        float[] depth = channelDepths(profile0, downstream, dominantUpstream, accumulation, channelCells,
                shape.radius, shape.depthBoost, visible, lake, stepCap, halfBaselineM, width, pixelSizeM);
        long t2b = System.nanoTime();
        // [v25-calibration 2026-12-10] depth-chain stats for field calibration (logChannelCalibration).
        logChannelCalibration(j0, i0, channelCells, accumulation, profile0, downstream, dominantUpstream,
                visible, lake, stepCap, halfBaselineM, shape.radius, shape.depthBoost, depth, width, pixelSizeM);
        // P1: real water levels - freeboard restored from the baseline slope's depth.
        float[] level = solveWaterLevels(surface, valleyReference, downstream, flood.order, flood.orderSize,
                visible, lake, channelCells, shape, depth, height, width, pixelSizeM, 1.0f);
        long t3 = System.nanoTime();
""", "FRN-2 pipeline reorder: P0 + reach-baseline depth + P1")

# ===== FRN-3: 相位 LOG - p0Levels/reachDepth 新槽, tangentSmooth 槽删 =====
patch("FRN", """        LOG.info("FluvialRiverNetwork.rasterizeHermiteChannels ({}, {}) n={} visible={} phases (ms): "
                        + "radius={} reachShape={} waterLevels={} centerlineGeometry={} centerlineSpline={} tributaryReshape={} "
                        + "tangentSmooth={} stampChannels={} total={}",
                j0, i0, n, visibleCount, millis(t0, t1), millis(t1, t2), millis(t2, t3), millis(t3, t4),
                millis(t4, t4a), millis(t4a, t4b), millis(t4b, t4c), millis(t4c, t5), millis(t0, t5));
""", """        LOG.info("FluvialRiverNetwork.rasterizeHermiteChannels ({}, {}) n={} visible={} phases (ms): "
                        + "radius={} reachShape={} p0Levels={} reachDepth={} waterLevels={} centerlineGeometry={} "
                        + "centerlineSpline={} tributaryReshape={} stampChannels={} total={}",
                j0, i0, n, visibleCount, millis(t0, t1), millis(t1, t2), millis(t2, t2a), millis(t2a, t2b),
                millis(t2b, t3), millis(t3, t4), millis(t4, t4a), millis(t4a, t4b), millis(t4b, t5),
                millis(t0, t5));
""", "FRN-3 phase LOG slots")

# ==== PART 1 END ====# ===== FRN-4a: solveWaterLevels javadoc 补 v35 双趟语义 =====
patch("FRN", """     * then made non-increasing downstream and relaxed toward their neighbours for a few passes
     * so the longitudinal profile is continuous before it is snapped to blocks. Lake cells keep
     * the lake's spill level exactly.</p>
     */
""", """     * then made non-increasing downstream and relaxed toward their neighbours for a few passes
     * so the longitudinal profile is continuous before it is snapped to blocks. Lake cells keep
     * the lake's spill level exactly.</p>
     *
     * <p>[v35-profile-first 2026-12-18] freeboardScale = 0 solves the freeboard-free
     * profile (P0) the reach-baseline slope is measured on; depth is null there and the
     * bank hold stands as-is. The full pass keeps its behaviour at freeboardScale = 1.</p>
     */
""", "FRN-4a solveWaterLevels javadoc: P0 semantics")

# ===== FRN-4b: solveWaterLevels 签名 + freeboardScale 尾参 (续行 44 空格, L1030 实测) =====
patch("FRN", """    private static float[] solveWaterLevels(float[] surface, float[] reference, int[] downstream,
                                            int[] order, int orderSize, boolean[] visible, float[] lake,
                                            int[] channelCells, ReachShape shape, float[] depth,
                                            int height, int width, float pixelSizeM) {
""", """    private static float[] solveWaterLevels(float[] surface, float[] reference, int[] downstream,
                                            int[] order, int orderSize, boolean[] visible, float[] lake,
                                            int[] channelCells, ReachShape shape, float[] depth,
                                            int height, int width, float pixelSizeM, float freeboardScale) {
""", "FRN-4b solveWaterLevels signature: freeboardScale")
# ===== FRN-4c: freeboard 门控 (P0 零 freeboard, 三元短路 null 安全) =====
patch("FRN", """            // [river-redo] freeboard follows the channel depth computed once in channelDepths (the
            // old duplicate W/WIDTH_DEPTH_RATIO here had drifted from the carver's copy); the old
            // 0.5-block floor (15 m) over-trenched every stream shallower than that.
            float centreDepthM = depth[idx];
            float freeboard = Math.max(FREEBOARD_MIN_M, FREEBOARD_DEPTH_FRACTION * centreDepthM);
""", """            // [river-redo] freeboard follows the channel depth computed once in channelDepths (the
            // old duplicate W/WIDTH_DEPTH_RATIO here had drifted from the carver's copy); the old
            // 0.5-block floor (15 m) over-trenched every stream shallower than that.
            // [v35-profile-first] the P0 pass (freeboardScale = 0) solves the freeboard-free
            // profile; depth is null there and the bank hold stands as-is.
            float freeboard = freeboardScale > 0.0f
                    ? Math.max(FREEBOARD_MIN_M, FREEBOARD_DEPTH_FRACTION * depth[idx])
                    : 0.0f;
""", "FRN-4c freeboard gated by freeboardScale")

# ===== FRN-5a: channelDepths javadoc 追加 v35 段 =====
patch("FRN", """     * boost) and the carver's copy (with both). This is the single source of truth.
     */
""", """     * boost) and the carver's copy (with both). This is the single source of truth.
     * [v35-profile-first 2026-12-18] the slope is a reach baseline now, not the one-step
     * downstream difference: reachSlope walks the trunk chain both ways over halfBaselineM per
     * side, so periodic dead-flat valley floors (the 500-1500 m stretches of the weir case)
     * read the surrounding relief instead of pinning the 5e-5 floor, and depth stays continuous
     * along the reach. The profile source is the P0 (freeboard-free) level pass, which breaks
     * the old depth->level->depth circularity.
     */
""", "FRN-5a channelDepths javadoc: reach baseline")
# ===== FRN-5b: channelDepths 签名 13 参 + reachSlope 调用 (续行 41 空格, L2064 实测) =====
patch("FRN", """    private static float[] channelDepths(float[] surface, int[] downstream, float[] accumulation,
                                         int[] channelCells, float[] radius, float[] boost,
                                         int width, float pixelSizeM) {
        float[] depth = new float[radius.length];
        float metres = Math.max(1.0f, pixelSizeM);
        HydrologyParallel.forEachTask(channelCells.length, position -> {
            int idx = channelCells[position];
            float slope = channelSlope(surface, idx, downstream[idx], width, pixelSizeM);
""", """    private static float[] channelDepths(float[] profile, int[] downstream, int[] dominantUpstream,
                                         float[] accumulation, int[] channelCells, float[] radius, float[] boost,
                                         boolean[] visible, float[] lake, int stepCap, float halfBaselineM,
                                         int width, float pixelSizeM) {
        float[] depth = new float[radius.length];
        float metres = Math.max(1.0f, pixelSizeM);
        HydrologyParallel.forEachTask(channelCells.length, position -> {
            int idx = channelCells[position];
            float slope = reachSlope(profile, idx, downstream, dominantUpstream, visible, lake,
                    stepCap, halfBaselineM, width, pixelSizeM);
""", "FRN-5b channelDepths signature + reachSlope call")

# ===== FRN-6: channelSlope 原位替换为 reachSlope + stepDistanceM (前半: 删除体+新javadoc) =====
patch("FRN", """    private static float channelSlope(float[] surface, int idx, int down, int width, float pixelSizeM) {
        if (surface == null || idx < 0 || down < 0) return 0.001f;
        int r = idx / width;
        int c = idx - r * width;
        int dr = Math.abs(down / width - r);
        int dc = Math.abs(down % width - c);
        float distanceM = (dr + dc == 2 ? 1.41421356f : 1.0f) * Math.max(1.0f, pixelSizeM);
        return Math.max(0.00005f, (surface[idx] - surface[down]) / distanceM);
    }
""", """    /**
     * [v35-profile-first 2026-12-18] Reach-baseline slope along the trunk chain, replacing the
     * one-step downstream difference (the weir case root: a dead-flat valley floor pinned the
     * slope to the floor and broke the width-depth ratio into a square wave). Walks downstream
     * (the sole successor) and upstream (the dominant contributor - the C2 chain convention) for
     * up to halfBaselineM each, stops early at outlets, heads, lake edges, invisible cells and
     * the halo step cap (the same floor((halo-1)/sqrt(2)) budget the centreline passes use, so
     * every walk stays inside the analysis window), and returns the total drop over the total
     * distance. Lakes end a walk: their flat surface would drag the baseline to the floor, and
     * the surrounding relief read at the lake rim is the honest approximation. The old 5e-5
     * floor stays (a zero slope would blow the ratio up instead of down), and a degenerate empty
     * window falls back to 0.001 (the old outlet default). [长期记忆: 141]
     */
    private static float reachSlope(float[] profile, int idx, int[] downstream, int[] dominantUpstream,
                                    boolean[] visible, float[] lake, int stepCap, float halfBaselineM,
                                    int width, float pixelSizeM) {
        if (profile == null || idx < 0 || stepCap < 1) return 0.001f;
        float metres = Math.max(1.0f, pixelSizeM);
        // Downstream walk: sole successor. Drop clamped at zero per step - the level solver
        // already made the profile non-increasing downstream; this is belt-and-braces.
        float dropDown = 0.0f;
        float distanceDownM = 0.0f;
        int cur = idx;
        for (int step = 0; step < stepCap && distanceDownM < halfBaselineM; step++) {
            int down = downstream[cur];
            if (down < 0 || !visible[down] || lake[down] > 0.0f) break;
            dropDown += Math.max(0.0f, profile[cur] - profile[down]);
            distanceDownM += stepDistanceM(cur, down, width, metres);
            cur = down;
        }
""", "FRN-6a channelSlope body -> reachSlope javadoc+signature")
patch("FRN", """        if (profile == null || idx < 0 || stepCap < 1) return 0.001f;
        float metres = Math.max(1.0f, pixelSizeM);
        // Downstream walk: sole successor. Drop clamped at zero per step - the level solver
        // already made the profile non-increasing downstream; this is belt-and-braces.
        float dropDown = 0.0f;
        float distanceDownM = 0.0f;
        int cur = idx;
        for (int step = 0; step < stepCap && distanceDownM < halfBaselineM; step++) {
            int down = downstream[cur];
            if (down < 0 || !visible[down] || lake[down] > 0.0f) break;
            dropDown += Math.max(0.0f, profile[cur] - profile[down]);
            distanceDownM += stepDistanceM(cur, down, width, metres);
            cur = down;
        }
""", """        if (profile == null || idx < 0 || stepCap < 1) return 0.001f;
        float metres = Math.max(1.0f, pixelSizeM);
        // Downstream walk: sole successor. Drop clamped at zero per step - the level solver
        // already made the profile non-increasing downstream; this is belt-and-braces.
        float dropDown = 0.0f;
        float distanceDownM = 0.0f;
        int cur = idx;
        for (int step = 0; step < stepCap && distanceDownM < halfBaselineM; step++) {
            int down = downstream[cur];
            if (down < 0 || !visible[down] || lake[down] > 0.0f) break;
            dropDown += Math.max(0.0f, profile[cur] - profile[down]);
            distanceDownM += stepDistanceM(cur, down, width, metres);
            cur = down;
        }
        // Upstream walk: dominant contributor, same budget on the other side.
        float dropUp = 0.0f;
        float distanceUpM = 0.0f;
        cur = idx;
        for (int step = 0; step < stepCap && distanceUpM < halfBaselineM; step++) {
            int up = dominantUpstream[cur];
            if (up < 0 || !visible[up] || lake[up] > 0.0f) break;
            dropUp += Math.max(0.0f, profile[up] - profile[cur]);
            distanceUpM += stepDistanceM(cur, up, width, metres);
            cur = up;
        }
        float totalDistanceM = distanceDownM + distanceUpM;
        if (totalDistanceM <= 0.0f) return 0.001f; // degenerate window: the old outlet default
        return Math.max(0.00005f, (dropDown + dropUp) / totalDistanceM);
    }

    /** [v35] Euclidean chain-step distance in metres between two D8 neighbours. */
    private static float stepDistanceM(int a, int b, int width, float metres) {
        int ra = a / width;
        int ca = a - ra * width;
        int rb = b / width;
        int cb = b - rb * width;
        int dr = Math.abs(rb - ra);
        int dc = Math.abs(cb - ca);
        return (dr + dc == 2 ? 1.41421356f : 1.0f) * metres;
    }
""", "FRN-6b reachSlope walks + stepDistanceM")
# ===== FRN-7a: calibration javadoc 坡度源更新 =====
patch("FRN", """     * of the depth chain - flow (accumulation km2), slope (read from the smoothed surface, same
     * source channelDepths uses since v25), width-depth ratio, confined radius in metres,
""", """     * of the depth chain - flow (accumulation km2), slope ([v35] the reach baseline on the P0
     * profile, same source channelDepths uses), width-depth ratio, confined radius in metres,
""", "FRN-7a calibration javadoc: slope source")

# ===== FRN-7b: calibration 签名 16 参 =====
patch("FRN", """    private static void logChannelCalibration(int j0, int i0, int[] channelCells, float[] accumulation,
            float[] reference, int[] downstream, float[] radius, float[] boost, float[] depth,
            int width, float pixelSizeM) {
""", """    private static void logChannelCalibration(int j0, int i0, int[] channelCells, float[] accumulation,
            float[] profile, int[] downstream, int[] dominantUpstream, boolean[] visible, float[] lake,
            int stepCap, float halfBaselineM, float[] radius, float[] boost, float[] depth,
            int width, float pixelSizeM) {
""", "FRN-7b calibration signature: reach params")

# ===== FRN-7c: calibration slope 重算走 reachSlope =====
patch("FRN", """            slopes[position] = channelSlope(reference, idx, downstream[idx], width, pixelSizeM);
""", """            slopes[position] = reachSlope(profile, idx, downstream, dominantUpstream, visible, lake,
                    stepCap, halfBaselineM, width, pixelSizeM);
""", "FRN-7c calibration slope: reachSlope")

# ==== PART 2 END ====# ===== FRN-10: v34 样条注释 ts 句改写 (ts 方法删除前, 引用唯一时点) =====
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