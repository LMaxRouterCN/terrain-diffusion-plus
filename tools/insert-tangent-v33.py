# -*- coding: utf-8 -*-
# insert-tangent-v33.py - [v33-tangent-smooth] 外科手术式施工脚本 (v28/v31/v32 工艺)
# 五文件 10 组 patch:
#   FRN    x4: 调用点+计时t4c / LOG相位 / 新方法smoothTangentField / dominantUpstream注释更新
#   Config x2: DEFAULT 常量 / readFloatInRange getter
#   HP     x7: ALGO 32->33 / DFV 8->9 / TileKey 尾字段 / 双构造(count=2) / persist writeFloat / load readFloat / diskPath -ts
#   PROPS  x1: 键播种 (tributary_merge_angle_deg 后)
# 幂等保护: FRN 已含 smoothTangentField 则直接退出; 锚点 assert 唯一性; CRLF/LF 探测保真。
# 设计稿(深夜四十二)两处笔误修正, 均有独立校准锚:
#   (1) Hann 核 w(s)=0.5(1+cos(pi|s|/H)): 中心满权边缘C1归零; 原稿 0.5(1-cos) 符号反了(中心0边缘1)。
#   (2) 窗半宽 half = floor(c*radius*K): radiusPixels 返回格单位(L673 channelDepths 当格用),
#       显示脚印=radius*K 已是格数, 原稿多除 metres 会把主河窗 ~100 步砍到 ~25 步。

import sys

ROOT = r"D:\Documents\mcmod\LMaxs Terrain Diffusion fork"
FRN   = ROOT + r"\common\src\main\java\com\github\xandergos\terraindiffusionmc\hydrology\FluvialRiverNetwork.java"
CFG   = ROOT + r"\common\src\main\java\com\github\xandergos\terraindiffusionmc\config\TerrainDiffusionConfig.java"
HP    = ROOT + r"\common\src\main\java\com\github\xandergos\terraindiffusionmc\hydrology\HydrologyProvider.java"
PROPS = ROOT + r"\common\src\main\resources\terrain-diffusion-mc.properties"


def load(path):
    with open(path, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    return text, nl


def save(path, text):
    with open(path, "wb") as f:
        f.write(text.encode("utf-8"))


def patch(text, nl, anchor, replacement, count, label):
    # 锚点唯一性断言: 找不到或多于预期都立即失败, 不做模糊匹配
    a = anchor.replace("\n", nl)
    r = replacement.replace("\n", nl)
    found = text.count(a)
    if found != count:
        print("[FAIL] %s: anchor found x%d, expected %d" % (label, found, count))
        sys.exit(1)
    print("[ok] %s" % label)
    return text.replace(a, r)


# ===================== FRN patch 3: 新方法全文 (LF 源, patch 时转实际行尾) =====================
METHOD = '''
    /**
     * [v33-tangent-smooth] Footprint-scale tangent smoothing - the fan-lobe / bracket fix.
     *
     * <p>The stamped tangents are hand-differenced over a two-cell window, so each D8 step
     * direction becomes a piecewise-constant platform of rational slopes; the ~100-px display
     * band turns every platform switch into a corner arc, and neighbouring arcs intersect
     * into the fan lobes (the 2026-12-15 complaint: banks reading as bracketed 30-degree
     * fans). This pass averages the tangent vectors along each channel cell's own trunk
     * chain - downstream = the sole successor, upstream = the dominant contributor, the C2
     * chain convention - over a Hann window sized to the cell's display footprint, then
     * renormalises: direction = weighted sum / |weighted sum|, length = the weighted average
     * length (geometry tangents are derivative-scaled, not unit; averaging the length keeps
     * the hermite consumers' scaling semantics). Positions are never touched, so anchors,
     * flow physics and cross-window determinism are preserved.</p>
     *
     * <p>Jacobi double buffer: every cell reads the pre-pass tangents (copied once) and
     * writes the geometry arrays, so the result is independent of iteration order and of
     * which analysis window computed it. On a constant platform the weighted sum is the
     * platform vector itself - direction and length identity up to float rounding; the exact
     * bit-equal fallback is river.tangent_smooth_footprint_widths = 0.</p>
     */
    private static void smoothTangentField(CenterlineGeometry geometry, int[] downstream,
            float[] accumulation, boolean[] visible, int[] channelCells,
            float[] radius, float widthExaggeration, int n) {
        // [v33] 0 disables the pass entirely (bit-equal v32 stamping).
        float widths = TerrainDiffusionConfig.riverTangentSmoothFootprintWidths();
        if (widths <= 0.0f) return;
        // Halo budget: the longest chain walk is a diagonal step (sqrt(2) cells per step), so
        // cap the half-window at floor((halo-1)/sqrt(2)) chain steps; every full window then
        // stays inside the analysis halo and reads no neighbour data. A small halo simply
        // means a small window - graceful degradation, never an out-of-halo read.
        int halo = TerrainDiffusionConfig.hydrologyAnalysisHalo();
        int stepCap = (int) Math.floor((halo - 1) / Math.sqrt(2.0));
        if (stepCap < 1) return; // degenerate halo: nothing to average over
        int[] dominantUpstream = computeDominantUpstream(downstream, accumulation, visible, channelCells, n);
        boolean[] onChannel = new boolean[n];
        for (int idx : channelCells) onChannel[idx] = true;
        // Hann kernel w(u) = 0.5(1 + cos(pi*u)), u = |step|/half in [0,1]: centre at full
        // weight, C1-zero at the window edge, scale-invariant across window sizes. (The
        // design note wrote 0.5(1 - cos(pi k/H)) - a sign slip that would zero the centre
        // and peak at the edge; the classical half-Hann is used instead.) Built once per
        // window: 1025 cosines, sub-millisecond, next to a seconds-scale tile generation.
        float[] hann = new float[1025];
        for (int j = 0; j <= 1024; j++) {
            hann[j] = 0.5f * (1.0f + (float) Math.cos(Math.PI * j / 1024.0));
        }
        // Jacobi shadow copies: reads come from here, writes go to the geometry arrays, so
        // smoothed neighbours never feed back within the same pass.
        float[] oldRow = new float[n];
        float[] oldCol = new float[n];
        for (int idx : channelCells) {
            oldRow[idx] = geometry.tangentRow()[idx];
            oldCol[idx] = geometry.tangentCol()[idx];
        }
        for (int idx : channelCells) {
            // Half-window in chain steps: c x display footprint radius (radiusPixels is in
            // grid cells; footprint = radius x K in cells - no metres conversion), capped by
            // the halo budget.
            float displayRadius = radius[idx] * widthExaggeration;
            int half = (int) Math.floor(widths * displayRadius);
            if (half > stepCap) half = stepCap;
            if (half < 1) continue; // sub-pixel footprint: nothing to average
            float sumR = 0.0f, sumC = 0.0f, lenSum = 0.0f, wSum = 0.0f;
            // Downstream arm (step 0 = the cell itself), then the upstream arm; the chain
            // truncates at network edges exactly as the C2 walks do (no kernel renorm on
            // truncation - accepted, deterministic).
            int c = idx;
            for (int step = 0; step <= half; step++) {
                float w = hann[(int) (1024.0f * step / half + 0.5f)];
                float tr = oldRow[c];
                float tc = oldCol[c];
                sumR += w * tr;
                sumC += w * tc;
                lenSum += w * (float) Math.sqrt(tr * tr + tc * tc);
                wSum += w;
                int dn = downstream[c];
                if (dn < 0 || !onChannel[dn]) break;
                c = dn;
            }
            c = idx;
            for (int step = 1; step <= half; step++) {
                int up = dominantUpstream[c];
                if (up < 0 || !onChannel[up]) break;
                c = up;
                float w = hann[(int) (1024.0f * step / half + 0.5f)];
                float tr = oldRow[c];
                float tc = oldCol[c];
                sumR += w * tr;
                sumC += w * tc;
                lenSum += w * (float) Math.sqrt(tr * tr + tc * tc);
                wSum += w;
            }
            // Direction = weighted sum / |weighted sum|; length = weighted average length
            // (design: transition segments rotate the direction, interpolate the length).
            float norm = (float) Math.sqrt(sumR * sumR + sumC * sumC);
            if (wSum <= 0.0f || norm < 1e-12f) continue; // degenerate window: keep the original
            float scale = (lenSum / wSum) / norm;
            geometry.tangentRow()[idx] = sumR * scale;
            geometry.tangentCol()[idx] = sumC * scale;
            clampVectorLength(geometry.tangentRow(), geometry.tangentCol(), idx, 1.35f);
        }
    }
'''


def main():
    # ---------- FRN ----------
    text, nl = load(FRN)
    if "smoothTangentField" in text:
        print("[skip] FRN already patched (idempotent guard)")
        sys.exit(0)
    # patch 1: 调用点 + 计时 t4c (插在 reshapeTributaryApproach 调用与 t4b 之后)
    text = patch(text, nl,
        "        reshapeTributaryApproach(geometry, downstream, accumulation, visible, lake, channelCells,\n"
        "                height, width);\n"
        "        long t4b = System.nanoTime();",
        "        reshapeTributaryApproach(geometry, downstream, accumulation, visible, lake, channelCells,\n"
        "                height, width);\n"
        "        long t4b = System.nanoTime();\n"
        "        // [v33-tangent-smooth] footprint-scale tangent field smoothing: the display band\n"
        "        // reads piecewise-constant rational-slope platforms, and platform switches become\n"
        "        // the corner arcs that intersect into the fan lobes. Runs after C2 (its Hermite\n"
        "        // replays then get averaged like any other segment) and before stamping reads it.\n"
        "        smoothTangentField(geometry, downstream, accumulation, visible, channelCells,\n"
        "                shape.radius, widthExaggeration, n);\n"
        "        long t4c = System.nanoTime();",
        1, "FRN call site + t4c")
    # patch 2: LOG 相位行 (字符串行 + 参数行)
    text = patch(text, nl,
        '                        + "stampChannels={} total={}",',
        '                        + "tangentSmooth={} stampChannels={} total={}",',
        1, "FRN LOG format")
    text = patch(text, nl,
        "                millis(t4, t4b), millis(t4b, t5), millis(t0, t5));",
        "                millis(t4, t4b), millis(t4b, t4c), millis(t4c, t5), millis(t0, t5));",
        1, "FRN LOG args")
    # patch 3: 新方法插入 (C2 javadoc 之前, computeDominantUpstream 之后)
    text = patch(text, nl,
        "    /**\n"
        "     * [v32-tributary-merge] C2 - display-layer confluence reshape (lab18 v4/v5).",
        METHOD + "\n"
        "    /**\n"
        "     * [v32-tributary-merge] C2 - display-layer confluence reshape (lab18 v4/v5).",
        1, "FRN smoothTangentField method")
    # patch 4: computeDominantUpstream javadoc 消费者计数 2->3
    text = patch(text, nl,
        "channel cell of every channel cell. Both the centre-line smoother and the tributary\n"
        "     * reshape pass walk trunk chains through it.",
        "channel cell of every channel cell. The centre-line smoother, the tributary\n"
        "     * reshape pass and the tangent smoother walk trunk chains through it.",
        1, "FRN dominantUpstream javadoc")
    save(FRN, text)

    # ---------- Config ----------
    text, nl = load(CFG)
    if "riverTangentSmoothFootprintWidths" in text:
        print("[skip] CFG already patched")
    else:
        # patch 5: DEFAULT 常量 (v32 DEFAULT 之后)
        text = patch(text, nl,
            "    private static final float DEFAULT_TRIBUTARY_MERGE_ANGLE_DEG = 30.0f;",
            "    private static final float DEFAULT_TRIBUTARY_MERGE_ANGLE_DEG = 30.0f;\n"
            "\n"
            "    /** [v33] Fallback for river.tangent_smooth_footprint_widths: tangent smoothing window in display footprints; 0 disables the pass. */\n"
            "    private static final float DEFAULT_RIVER_TANGENT_SMOOTH_FOOTPRINT_WIDTHS = 1.0f;",
            1, "CFG DEFAULT")
        # patch 6: getter (v32 getter 之后)
        text = patch(text, nl,
            "    public static float riverTributaryMergeAngleDeg() {\n"
            "        return readFloatInRange(\"river.tributary_merge_angle_deg\",\n"
            "                DEFAULT_TRIBUTARY_MERGE_ANGLE_DEG, 0.0f, 89.0f);\n"
            "    }",
            "    public static float riverTributaryMergeAngleDeg() {\n"
            "        return readFloatInRange(\"river.tributary_merge_angle_deg\",\n"
            "                DEFAULT_TRIBUTARY_MERGE_ANGLE_DEG, 0.0f, 89.0f);\n"
            "    }\n"
            "\n"
            "    /** [v33] Footprint-scale tangent smoothing window in display radii; 0 disables the pass (v32 stamping). */\n"
            "    public static float riverTangentSmoothFootprintWidths() {\n"
            "        return readFloatInRange(\"river.tangent_smooth_footprint_widths\",\n"
            "                DEFAULT_RIVER_TANGENT_SMOOTH_FOOTPRINT_WIDTHS, 0.0f, 8.0f);\n"
            "    }",
            1, "CFG getter")
        save(CFG, text)

    # ---------- HydrologyProvider ----------
    text, nl = load(HP)
    if "tangentSmoothFootprintWidths" in text:
        print("[skip] HP already patched")
    else:
        # patch 7: ALGORITHM_VERSION 32 -> 33 (注释链最前加 v33 段)
        text = patch(text, nl,
            "= 32; // [v31-three-freedom 2026-12-12]",
            "= 33; // [v33-tangent-smooth 2026-12-16] tangent field smoothing joins the cache identity; identical inputs give different geometry, so per the v23 errata rule the version bumps and old tiles regenerate. // [v31-three-freedom 2026-12-12]",
            1, "HP ALGO 32->33")
        # patch 8: DISK_FORMAT_VERSION 8 -> 9
        text = patch(text, nl,
            "= 8; // [v31] identity block grows by 8 three-freedom floats",
            "= 9; // [v33] identity block grows by the tangent-smoothing ts float // [v31] identity block grows by 8 three-freedom floats",
            1, "HP DFV 8->9")
        # patch 9: TileKey record 尾字段
        text = patch(text, nl,
            "float bankInnerFraction, float bankInnerLambdaWidths) {} // [v22] K + [v24] G + [v28] meander law fields are part of the cache identity",
            "float bankInnerFraction, float bankInnerLambdaWidths, float tangentSmoothFootprintWidths) {} // [v22] K + [v24] G + [v28] meander law + [v33] ts fields are part of the cache identity",
            1, "HP TileKey field")
        # patch 10: 双构造调用 (count=2)
        text = patch(text, nl,
            "TerrainDiffusionConfig.bankInnerWavelengthWidths()); // [v22] K + [v24] G + [v28] meander law in the key",
            "TerrainDiffusionConfig.bankInnerWavelengthWidths(), TerrainDiffusionConfig.riverTangentSmoothFootprintWidths()); // [v22] K + [v24] G + [v28] meander law + [v33] ts in the key",
            2, "HP both TileKey constructions")
        # patch 11: persist writeFloat (bankInnerLambdaWidths 行后插)
        text = patch(text, nl,
            "                    out.writeFloat(key.bankInnerLambdaWidths); // [v31] three freedoms: cache identity part",
            "                    out.writeFloat(key.bankInnerLambdaWidths); // [v31] three freedoms: cache identity part\n"
            "                    out.writeFloat(key.tangentSmoothFootprintWidths); // [v33-tangent-smooth] cache identity part",
            1, "HP persist writeFloat")
        # patch 12: load readFloat (条件链尾拆开续行)
        text = patch(text, nl,
            "                    || in.readFloat() != key.bankInnerLambdaWidths) { // [v22] K + [v24] G + [v28] meander law: cache identity parts + [v31] three freedoms",
            "                    || in.readFloat() != key.bankInnerLambdaWidths\n"
            "                    || in.readFloat() != key.tangentSmoothFootprintWidths) { // [v22] K + [v24] G + [v28] meander law: cache identity parts + [v31] three freedoms + [v33] ts",
            1, "HP load readFloat")
        # patch 13: diskPath -ts 段尾
        text = patch(text, nl,
            ' + "-bi" + key.bankInnerFraction + "-" + key.bankInnerLambdaWidths) // [v28] meander law part of the on-disk cache identity',
            ' + "-bi" + key.bankInnerFraction + "-" + key.bankInnerLambdaWidths + "-ts" + key.tangentSmoothFootprintWidths) // [v28] meander law + [v33] ts part of the on-disk cache identity',
            1, "HP diskPath -ts")
        save(HP, text)

    # ---------- properties ----------
    text, nl = load(PROPS)
    if "tangent_smooth_footprint_widths" in text:
        print("[skip] PROPS already patched")
    else:
        # patch 14: 键播种 (v32 键后, 同"显示几何"区块)
        text = patch(text, nl,
            "river.tributary_merge_angle_deg=30.0",
            "river.tributary_merge_angle_deg=30.0\n"
            "# [v33] Tangent smoothing window in display footprints; 0 disables the pass.\n"
            "river.tangent_smooth_footprint_widths=1.0",
            1, "PROPS key")
        save(PROPS, text)

    print("ALL PATCHES DONE: FRN x4, CFG x2, HP x7, PROPS x1")


if __name__ == "__main__":
    main()