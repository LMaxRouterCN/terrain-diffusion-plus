# ===== FRN-4a: solveWaterLevels javadoc 补 v35 双趟语义 =====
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

# ==== PART 2 END ====