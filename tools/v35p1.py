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

# ==== PART 1 END ====