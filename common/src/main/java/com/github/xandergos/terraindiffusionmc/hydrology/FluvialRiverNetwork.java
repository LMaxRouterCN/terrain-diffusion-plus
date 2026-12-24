package com.github.xandergos.terraindiffusionmc.hydrology;

import com.github.xandergos.terraindiffusionmc.biome.TerrainBiomeRegistry;
import com.github.xandergos.terraindiffusionmc.biome.TerrainBiomeSettlement;
import com.github.xandergos.terraindiffusionmc.pipeline.BiomeClassifier;
import com.github.xandergos.terraindiffusionmc.pipeline.WorldPipelineModelConfig;
import com.github.xandergos.terraindiffusionmc.config.TerrainDiffusionConfig;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.Arrays;

/**
 * Deterministic drainage topology extracted from the generated DEM.
 *
 * <p>This class deliberately does not carve terrain. It computes drainage, downstream load,
 * a stable water level, and a smooth rasterised channel footprint. The footprint is produced
 * from cubic Hermite segments with deterministic low-frequency meandering. Detailed terrain
 * carving is handled by {@link DetailedRiverCarver}.</p>
 */
public final class FluvialRiverNetwork {
    private static final Logger LOG = LoggerFactory.getLogger(FluvialRiverNetwork.class);
    private static final float SEA_LEVEL_METERS = 0.0f;
    private static final float MIN_VISIBLE_FLOW = 0.18f;
    private static final float RILL_FLOW = 0.16f;
    private static final float LAKE_MIN_DEPTH_M = 0.75f;
    // A standing body that is small, shallow and not river-fed is a puddle, not a lake.
    private static final float LAKE_PUDDLE_AREA_M2 = 135_000.0f;
    private static final float LAKE_PUDDLE_DEPTH_M = 15.0f;
    private static final float LAKE_PUDDLE_FLOW_GATE = 0.5f;
    // Lake beds are bowls: the extra excavation below the natural fill depth ramps from nothing at
    // the shore to a share of the body's deepest point in its middle.
    private static final float LAKE_BOWL_DEPTH_FRACTION = 0.9f;
    private static final float LAKE_BOWL_MIN_BLOCKS = 2.0f;
    private static final float LAKE_BOWL_MAX_BLOCKS = 12.0f;
    private static final float LAKE_BOWL_RADIUS_FRACTION = 0.25f;
    private static final float LAKE_BOWL_MIN_RADIUS_PX = 4.0f;
    private static final float LAKE_BOWL_MAX_RADIUS_PX = 40.0f;
    // [river-redo] Channel size is a physical law, not a pixel budget: W(A) = coef * A^exp
    // metres over the runoff-weighted catchment A (km2), clamped to a real-world range.
    // Supersedes the 16-pixel cap that pinned every trunk to a constant width.
    private static final float CHANNEL_WIDTH_COEF_M = 2.2f;
    private static final float CHANNEL_WIDTH_EXP = 0.4f;
    private static final float MIN_CHANNEL_RADIUS_M = 0.75f;
    private static final float MAX_CHANNEL_RADIUS_M = 500.0f;
    private static final float MAX_CENTERLINE_DISPLACEMENT_PX = 2.5f; // [v30-corner-rounding 2026-12-11] 0.48 px pinned each centre to its D8 cell, so the 3-pass kernel could never round the quantised 45-degree corners and stamped shorelines came out as exact staircase diagonals (fan-seam root). 2.5 px rounds the ~1-cell Bresenham zigzag yet stays far below channel spacing.
    /** [v34-centerline-spline] Position budget of the spline pass, measured from the same
     * meandered origin as the 3-pass leash. The D8 lattice folds the true valley line by
     * ~10 px at a ~35 px period (lab31); 10 px lets the cubic fit flatten that fold while
     * staying an order below the meander amplitudes it must preserve. */
    private static final float MAX_SPLINE_DISPLACEMENT_PX = 10.0f;
    /** [v34-centerline-spline] Pin weight of a confluence anchor inside a fit window. Real
     * bends are anchored truth and D8 pseudo-bends are noise; 1e6 against Hann weights of
     * O(1) turns the anchor into an interpolator the local cubic must pass through. */
    private static final double ANCHOR_PIN_WEIGHT = 1e6;
    // [river-redo] Width-to-depth ratio is a live function of the reach, not a constant: wide
    // shallow trunks on gentle slopes, narrow deep mountain steps. WDR_BASE is the same base the
    // old constant used (natural rivers ~10-40); the discharge term follows downstream hydraulic
    // geometry (Leopold-Maddock), the slope exponent is calibrated to the old carver steepness
    // factor's magnitude rather than taken from literature — treat it as a tunable.
    private static final float WDR_BASE = 20.0f;
    private static final float WDR_FLOW_REF_KM2 = 100.0f;
    private static final float WDR_FLOW_EXP = 0.1f;
    private static final float WDR_SLOPE_REF = 0.05f;
    private static final float WDR_SLOPE_EXP = 0.3f; // [v22-manning 2026-12-09] uniform-flow (Manning) depth law D ~ S^-0.3 => WDR ~ S^0.3; old 0.5 over-deepened gentle lowlands ~4x
    // [wdr-v20 2026-12-08] the [8,120] width-to-depth clamp bounds are gone per max - no manual clamp, the live ratio runs
    // open. In the v19 reflection table only the floor 8 ever bound (gentle slopes); ceiling 120
    // never fired. Effect: gentle lowland rivers dig deeper; steep steps unchanged.
    /** [v36-bank-stability 2026-12-18] Minimum width-to-depth ratio an alluvial channel can hold:
     * below ~8 the bank height grows past what alluvial banks can stand, so the channel widens or
     * aggrades instead of digging deeper (field single-thread rivers sit at W/D ~8-40+; bedrock
     * canyons go lower and are already paid for by the confinement depth boost below, floor 4).
     * Restores the v19 floor that v20 removed ("no manual limits") - that floor was load-bearing
     * physics, not a cosmetic clamp: without it the Manning tail (WDR ~ S^0.3) runs down to 1.6-2.5
     * on dead-flat reaches pinned at the 5e-5 slope guard and carves 5 m slots through 12 m rivers
     * (the 4861,-2029 pit). Max 2026-12-18: "不在乎原来的设计,按最贴近现实最完美的解法".
     * The depth cap is scale-free: D <= W / 8 - small streams cap shallow, trunks cap deep. */
    private static final float WDR_BANK_FLOOR = 8.0f;

    // --- Reach shaping (valley confinement, meanders, bank-held water) -------------------------
    // The reference surface for all of these is the smooth (pre-detail-noise) elevation when the
    // caller has one, so a channel's valley is measured against real relief, not the dither.
    /** A cross-valley scan stops where the ground has risen this much above the channel. */
    private static final float VALLEY_FLOOR_RISE_M = 18.0f;
    /** Farthest the cross-valley scan looks to either side, in metres (about 16 native pixels). */
    private static final float VALLEY_FLOOR_SCAN_M = 480.0f;
    /** A channel may take at most this share of its valley floor as width. */
    private static final float CONFINEMENT_FRACTION = 0.72f;
    /** Width lost to confinement comes back as depth, up to this factor. */
    private static final float MAX_CONFINEMENT_DEPTH_BOOST = 2.0f;
    /** A meander offset stops where the ground climbs this much above the channel cell.
 * [v29-display-climb 2026-12-11] the use site multiplies this by the width exaggeration (K),
 * so the gate scales into display space together with the amplitude it bounds. */
    private static final float MEANDER_CLIMB_M = 3.0f;
    /** Flow direction for the perpendicular is taken this far downstream, in metres. */
    private static final float TANGENT_REACH_M = 240.0f;
    /** The water surface sits at this quantile of the cross-section, minus freeboard. */
    private static final float BANK_HOLD_QUANTILE = 0.15f;
    private static final float BANK_HOLD_SPAN_RADII = 1.25f;
    private static final float FREEBOARD_MIN_M = 2.0f; // [river-redo] physical floor; was 0.5 s1-blocks = 15 m, which over-trenched small streams
    private static final float FREEBOARD_DEPTH_FRACTION = 0.35f;
    /** Passes of the 0.5 self / 0.25 down / 0.25 mean-up relaxation of the water surface. */
    private static final int LEVEL_SMOOTHING_PASSES = 6;
    /** The valley influence mask reaches this many channel radii from the centreline. */
    private static final float VALLEY_INFLUENCE_RADII = 2.5f;
    private static final float EPS = 1e-5f;
    private static final float CHANNEL_SAMPLE_STEP_PX = 0.20f;
    /** [v41-braid-capacity 2026-12-24] Minimum dry bar between two active threads, display px:
     *  the defining braid constraint (threads separated by exposed bars) that the v40 thread
     *  count law lacked entirely. Internal constant, not a key (key-explosion guard). */
    private static final float BRAIDED_BAR_MIN_PX = 1.0f;
    /** [v40-braided-weave] Share exponent: thread radius and depth scale as mother * share^0.4
     *  (flow-preserving miniature, width/depth holds). */
    private static final float BRAIDED_THREAD_SHARE_EXP = 0.4f;
    /** [v40-braided-weave] Weave phase seed: an independent value-noise lattice (v31 pattern). */
    private static final long BRAIDED_WEAVE_SEED = 0x3C6EF35FL;
    private static final int RIVER_BIOME_DILATION_BLOCKS = 2;
    private static final int CHANNEL_LOCK_COUNT = 4096;
    private static final int[] DR = {-1,-1,-1, 0,0, 1,1,1};
    private static final int[] DC = {-1, 0, 1,-1,1,-1,0,1};
    private static final float[] DISTANCE_PIXELS = {
            1.41421356f, 1.0f, 1.41421356f, 1.0f,
            1.0f, 1.41421356f, 1.0f, 1.41421356f
    };

    private FluvialRiverNetwork() {}

    /**
     * Upstream river load that enters this analysis window across its boundary.
     *
     * <p>Each entry adds a coarse-resolution accumulation (effective runoff area in km²,
     * the same units as the accumulated cell loads) to the given window cell, before the
     * downstream propagation of {@link #build} accumulates it through the window. Indices
     * are flat cell offsets within the window (row-major, {@code row * width + col}).</p>
     */
    public record BoundaryInflow(int[] cellIndices, float[] flows) {
        public BoundaryInflow {
            if (cellIndices.length != flows.length) {
                throw new IllegalArgumentException("BoundaryInflow arrays must have equal length");
            }
        }
    }

    /**
     * Supplies the upstream load entering the window, once its drainage is known.
     *
     * <p>Resolved after the flood rather than before it because where the load may be placed
     * depends on the flood's own routing: the window border is the flood's outlet, so cells
     * beside it drain straight back out, and load put there leaves without ever reaching the
     * tile. Only {@code downstream} says which cells carry water inward.</p>
     */
    @FunctionalInterface
    public interface BoundaryInflowResolver {
        /** @param downstream flood-resolved D8 links over the window; -1 at an outlet */
        BoundaryInflow resolve(int[] downstream);
    }

    public static int analysisPaddingPixels(float pixelSizeM) {
        float meters = Math.max(768.0f, pixelSizeM * 10.0f);
        int pad = (int) Math.ceil(meters / Math.max(1.0f, pixelSizeM));
        return Math.max(48, Math.min(192, pad));
    }

    public static RiverTopology build(long seed, int i0, int j0, float[] elevation, float[] climate,
                                      int height, int width, float pixelSizeM,
                                      boolean blockSourcesBelowElevation, float minimumSourceElevationM) {
        return build(seed, i0, j0, elevation, climate, height, width, pixelSizeM,
                blockSourcesBelowElevation, minimumSourceElevationM, null);
    }

    /**
     * Builds the river topology, additionally injecting upstream loads that enter the analysis
     * window across its boundary. {@code boundaryInflowResolver} may be null, in which case
     * behaviour is identical to the single-window build.
     */
    public static RiverTopology build(long seed, int i0, int j0, float[] elevation, float[] climate,
                                      int height, int width, float pixelSizeM,
                                      boolean blockSourcesBelowElevation, float minimumSourceElevationM,
                                      BoundaryInflowResolver boundaryInflowResolver) {
        return build(seed, i0, j0, elevation, climate, height, width, pixelSizeM,
                blockSourcesBelowElevation, minimumSourceElevationM, boundaryInflowResolver, null);
    }

    /**
     * As above, with the smooth elevation the detail noise was added to. Valley widths, meander
     * limits and bank heights are measured against it, so a channel's shape follows the real
     * relief rather than the dither; null falls back to {@code elevation}.
     */
    public static RiverTopology build(long seed, int i0, int j0, float[] elevation, float[] climate,
                                      int height, int width, float pixelSizeM,
                                      boolean blockSourcesBelowElevation, float minimumSourceElevationM,
                                      BoundaryInflowResolver boundaryInflowResolver, float[] smoothElevation) {
        int n = Math.multiplyExact(height, width);
        if (elevation.length != n) {
            throw new IllegalArgumentException("elevation length does not match grid shape");
        }
        if (height <= 2 || width <= 2) {
            return RiverTopology.empty(height, width);
        }

        long t0 = System.nanoTime();
        // Strip-parallel flood with exact per-strip dendrogram pass-through (see the
        // runPriorityFloodParallel javadoc). Filled values match the sequential reference
        // exactly; drainage tie-breaking in flat lake surfaces may differ (valid either way),
        // and is machine-independent because the strip count is fixed, not CPU-derived.
        // Validated against runPriorityFloodSequential by HydrologyFloodValidation.
        PriorityFlood flood = runDrainage(elevation, height, width);
        long t1 = System.nanoTime();
        BoundaryInflow boundaryInflow = boundaryInflowResolver == null ? null
                : boundaryInflowResolver.resolve(flood.downstream);
        float[] accumulation = accumulateRunoff(elevation, climate, flood.downstream, flood.order,
                flood.orderSize, height, width, pixelSizeM, boundaryInflow);
        long t2 = System.nanoTime();
        boolean[] visible = selectVisibleNetwork(elevation, climate, accumulation, flood.downstream, flood.order,
                flood.orderSize, height, width, i0, j0, blockSourcesBelowElevation, minimumSourceElevationM);
        long t3 = System.nanoTime();

        float[] profile = new float[n];
        float[] load = new float[n];
        float[] lake = new float[n];
        float[] waterSurface = new float[n];
        Arrays.fill(waterSurface, Float.NaN);
        // [v37-pond-breach 2026-12-22] per grid cell, the lowest river water surface any stamp wrote onto it (NaN = never stamped); the pond-breach pass reads it as the spill level a river offers a pond.
        float[] riverSurfaceMin = new float[n];
        Arrays.fill(riverSurfaceMin, Float.NaN);

        WaterBodies lakeBodies = rasterizeLakes(elevation, flood.filledSurface, accumulation, flood.downstream, flood.order,
                flood.orderSize, lake, load, waterSurface, height, width, pixelSizeM);
        long t4 = System.nanoTime();
        float[] valleyInfluence = new float[n];
        float[] depthBoost = new float[n];
        float[] channelRadius = new float[n]; // [river-redo] per-cell channel half-width, filled at stamp time
        float[] channelDepth = new float[n]; // [river-redo] per-cell centre depth in metres, filled at stamp time
        float[] valleyReference = smoothElevation != null && smoothElevation.length == n ? smoothElevation : elevation;
        rasterizeHermiteChannels(seed, i0, j0, elevation, valleyReference, flood, accumulation,
                visible, lake, profile, load, waterSurface, valleyInfluence, depthBoost, channelRadius, channelDepth, riverSurfaceMin,
                height, width, pixelSizeM);
        long t5 = System.nanoTime();

        LOG.info("FluvialRiverNetwork.build ({}, {}) n={} phases (ms): priorityFlood={} accumulateRunoff={} "
                        + "selectVisibleNetwork={} rasterizeLakes={} rasterizeChannels={} total={}",
                j0, i0, n, millis(t0, t1), millis(t1, t2), millis(t2, t3), millis(t3, t4), millis(t4, t5),
                millis(t0, t5));

        // [v37-pond-breach 2026-12-22] a pond surface hanging more than the configured threshold above the lowest river surface stamped over it belongs to a breached pond: it drains to that spill level. Runs after stamping (riverSurfaceMin complete) and before the water-surface low-pass.
        breachHighPonds(lakeBodies, lake, waterSurface, riverSurfaceMin, elevation, flood.filledSurface,
                TerrainDiffusionConfig.riverPondBreachThresholdM(), n);

        // [v30-level-merge] one gentle 3x3 low-pass over the stamped surface (centre 0.5,
        // neighbourhood mean 0.5, wet cells only) so max-merged levels of overlapping stamps
        // ramp into each other instead of meeting in a one-metre wall.
        smoothWaterSurface(profile, waterSurface, height, width);
        return new RiverTopology(profile, load, lake, waterSurface, valleyInfluence, depthBoost, channelRadius, channelDepth, height, width);
    }

    private static long millis(long fromNanos, long toNanos) {
        return (toNanos - fromNanos) / 1_000_000L;
    }

    public static void applyRiverBiomesFromWindow(short[] biomes, float[] climate, RiverTopology rivers,
                                                   int row0, int col0, int height, int width) {
        int n = Math.multiplyExact(height, width);
        if (biomes == null || biomes.length != n || rivers == null) return;
        if (row0 < 0 || col0 < 0 || row0 + height > rivers.height() || col0 + width > rivers.width()) {
            throw new IllegalArgumentException("River biome crop is outside the source window");
        }

        // Biomes are sampled on Minecraft's quart grid. Dilating the exact water footprint by two
        // blocks ensures narrow sources still select river/frozen_river at nearby quart samples.
        int margin = RIVER_BIOME_DILATION_BLOCKS;
        int maskHeight = height + margin * 2;
        int maskWidth = width + margin * 2;
        boolean[] influence = new boolean[Math.multiplyExact(maskHeight, maskWidth)];
        HydrologyParallel.forEachRow(0, maskHeight, maskWidth, r -> {
            int sourceRow = row0 + r - margin;
            if (sourceRow < 0 || sourceRow >= rivers.height()) return;
            for (int c = 0; c < maskWidth; c++) {
                int sourceCol = col0 + c - margin;
                if (sourceCol < 0 || sourceCol >= rivers.width()) continue;
                influence[r * maskWidth + c] = Float.isFinite(
                        rivers.waterSurface()[sourceRow * rivers.width() + sourceCol]);
            }
        });
        for (int pass = 0; pass < margin; pass++) {
            boolean[] source = influence.clone();
            HydrologyParallel.forEachRow(0, maskHeight, maskWidth, r -> {
                for (int c = 0; c < maskWidth; c++) {
                    int index = r * maskWidth + c;
                    if (source[index]) continue;
                    for (int k = 0; k < 8; k++) {
                        int nr = r + DR[k];
                        int nc = c + DC[k];
                        if (nr >= 0 && nr < maskHeight && nc >= 0 && nc < maskWidth
                                && source[nr * maskWidth + nc]) {
                            influence[index] = true;
                            break;
                        }
                    }
                }
            });
        }

        HydrologyParallel.forEachRow(0, height, width, r -> {
            int targetOffset = r * width;
            int maskOffset = (r + margin) * maskWidth + margin;
            for (int c = 0; c < width; c++) {
                if (!influence[maskOffset + c]) continue;
                int targetIndex = targetOffset + c;
                short current = biomes[targetIndex];
                if (isOceanOrShore(current)) continue;
                float temp = climate != null && climate.length >= n ? climate[targetIndex] : 8.0f;
                biomes[targetIndex] = temp < 0.0f ? TerrainBiomeRegistry.instance().frozenRiverBiomeIndex() : TerrainBiomeRegistry.instance().riverBiomeIndex();
            }
        });
    }

    public static byte encodeWaterMask(float channelProfile, float channelLoad, float lakeDepth) {
        float channel = clamp01(channelProfile) * (0.55f + 0.45f * clamp01(channelLoad));
        float lakeValue = clamp01(lakeDepth / 24.0f);
        float value = Math.max(channel, lakeValue);
        if (value <= 0.0f) return 0;
        return (byte) Math.max(1, Math.min(255, Math.round(value * 255.0f)));
    }

    /**
     * Floor on the region river-density multiplier. Rivers are never fully disabled by the
     * region gate (avoids a hard visible cutoff at the noise field's boundary); at this floor
     * the effective flow threshold is ~8x normal, so only the largest trunk rivers survive.
     */
    private static final float MIN_RIVER_DENSITY = 0.12f;

    /**
     * Large-wavelength multiplier (0..1) on how easily a cell qualifies as a river, sampled
     * from the same region-noise field {@link BiomeClassifier} uses to gate rare biomes. Low
     * values raise the effective {@link #RILL_FLOW} threshold, thinning rivers out smoothly
     * across whole regions instead of per-cell.
     */
    private static float riverDensity(float worldX, float worldZ) {
        float normalized = clamp01((BiomeClassifier.sampleRegionNoise(worldX, worldZ) + 1f) * 0.5f);
        float smooth = normalized * normalized * (3f - 2f * normalized);
        return MIN_RIVER_DENSITY + (1f - MIN_RIVER_DENSITY) * smooth;
    }

    /** Below this annual precipitation, rivers are gated down to {@link #PRECIP_DENSITY_FLOOR}. */
    private static final float PRECIP_LOW_MM = 700.0f;

    /** Above this annual precipitation, the precipitation gate no longer suppresses rivers. */
    private static final float PRECIP_HIGH_MM = 1200.0f;

    /** Density multiplier at 0mm precipitation: effective flow threshold is ~8x normal there. */
    private static final float PRECIP_DENSITY_FLOOR = 0.12f;

    /** Density multiplier right at {@link #PRECIP_LOW_MM}: effective flow threshold is ~2.5x normal there. */
    private static final float PRECIP_DENSITY_MID = 0.4f;

    /**
     * Multiplier (0..1) on how easily a cell qualifies as a river, driven directly by local
     * annual precipitation. Rivers are heavily suppressed below {@link #PRECIP_LOW_MM}, mildly
     * suppressed between {@link #PRECIP_LOW_MM} and {@link #PRECIP_HIGH_MM}, and unaffected above
     * {@link #PRECIP_HIGH_MM}. This is deliberately separate from {@link #riverDensity}, which
     * only encodes large-scale regional variety unrelated to climate.
     */
    private static float precipitationDensity(float precipMm) {
        if (precipMm <= 0.0f) return PRECIP_DENSITY_FLOOR;
        if (precipMm < PRECIP_LOW_MM) {
            float smooth = smoothstep(clamp01(precipMm / PRECIP_LOW_MM));
            return PRECIP_DENSITY_FLOOR + (PRECIP_DENSITY_MID - PRECIP_DENSITY_FLOOR) * smooth;
        }
        if (precipMm < PRECIP_HIGH_MM) {
            float smooth = smoothstep(clamp01((precipMm - PRECIP_LOW_MM) / (PRECIP_HIGH_MM - PRECIP_LOW_MM)));
            return PRECIP_DENSITY_MID + (1.0f - PRECIP_DENSITY_MID) * smooth;
        }
        return 1.0f;
    }

    /** Grid spacing (pixels) between direct {@link #riverDensity} samples; see {@link RiverDensityField}. */
    private static final int REGION_DENSITY_STRIDE = 64;

    /**
     * {@link #riverDensity} is driven by {@code BiomeClassifier}'s region-noise field, which only
     * has a ~5000-block wavelength (see {@code BiomeClassifier.REGION_NOISE}). Evaluating that
     * noise once per native pixel is tens of millions of wasted FastNoiseLite calls per tile for a
     * value that barely changes over thousands of pixels. This samples it on a coarse grid instead
     * and bilinearly interpolates, matching the coarse-grid pattern used elsewhere in the pipeline
     * (e.g. {@code LaplacianUtils.localBaselineTemperature}).
     */
    private static final class RiverDensityField {
        private final float[] values;
        private final int coarseWidth;
        private final int coarseHeight;

        private RiverDensityField(float[] values, int coarseWidth, int coarseHeight) {
            this.values = values;
            this.coarseWidth = coarseWidth;
            this.coarseHeight = coarseHeight;
        }

        static RiverDensityField build(int i0, int j0, int height, int width) {
            int coarseWidth = (width - 1) / REGION_DENSITY_STRIDE + 2;
            int coarseHeight = (height - 1) / REGION_DENSITY_STRIDE + 2;
            float[] values = new float[coarseWidth * coarseHeight];
            HydrologyParallel.forEachIndex(0, values.length, idx -> {
                int cr = idx / coarseWidth;
                int cc = idx - cr * coarseWidth;
                float worldX = j0 + cc * (float) REGION_DENSITY_STRIDE;
                float worldZ = i0 + cr * (float) REGION_DENSITY_STRIDE;
                values[idx] = riverDensity(worldX, worldZ);
            });
            return new RiverDensityField(values, coarseWidth, coarseHeight);
        }

        float sample(int r, int c) {
            float gy = r / (float) REGION_DENSITY_STRIDE;
            float gx = c / (float) REGION_DENSITY_STRIDE;
            int y0 = (int) gy;
            int x0 = (int) gx;
            float fy = gy - y0;
            float fx = gx - x0;
            int y1 = Math.min(y0 + 1, coarseHeight - 1);
            int x1 = Math.min(x0 + 1, coarseWidth - 1);
            float v00 = values[y0 * coarseWidth + x0];
            float v01 = values[y0 * coarseWidth + x1];
            float v10 = values[y1 * coarseWidth + x0];
            float v11 = values[y1 * coarseWidth + x1];
            float top = v00 + (v01 - v00) * fx;
            float bottom = v10 + (v11 - v10) * fx;
            return top + (bottom - top) * fy;
        }
    }

    private static boolean[] selectVisibleNetwork(float[] elevation, float[] climate, float[] accumulation,
                                                   int[] downstream, int[] order, int orderSize,
                                                   int height, int width, int i0, int j0,
                                                   boolean blockLowSources, float minimumSourceElevationM) {
        int n = elevation.length;
        boolean[] candidate = new boolean[n];
        boolean[] hasCandidateUpstream = new boolean[n];
        RiverDensityField density = RiverDensityField.build(i0, j0, height, width);
        boolean hasClimate = climate != null && climate.length >= 4 * n;
        HydrologyParallel.forEachIndex(0, n, idx -> {
            int r = idx / width;
            int c = idx - r * width;
            float precipDensity = hasClimate ? precipitationDensity(climate[2 * n + idx]) : 1.0f;
            // [v21-throughflow 2026-12-08] The precipitation gate judges where rivers are BORN, not
            // where they may flow: rim cells (the 2-cell window border) are where boundary inflow
            // enters, so they face the relaxed bar (regional density only, no local-rain penalty) -
            // a through-river entering a dry window must not die on the seam (HYDROLOGY.md 14 #3).
            boolean rim = r <= 1 || c <= 1 || r >= height - 2 || c >= width - 2;
            float threshold = RILL_FLOW / (density.sample(r, c) * (rim ? 1.0f : precipDensity));
            candidate[idx] = elevation[idx] > SEA_LEVEL_METERS && accumulation[idx] >= threshold;
        });
        HydrologyParallel.forEachIndex(0, n, idx -> {
            if (candidate[idx] && downstream[idx] >= 0) {
                // Concurrent writes are idempotent: every writer stores the same true value.
                hasCandidateUpstream[downstream[idx]] = true;
            }
        });
        // [v21-throughflow 2026-12-08] Through-flow sweep, Nile mode (HYDROLOGY.md 14 #3): local
        // rain decides whether a river can be born here, but upstream water carries a live river
        // across dry land. Headwaters-to-outlets pass: a candidate cell feeds its downstream
        // neighbour through the relaxed bar (no local-precipitation penalty), so candidacy
        // propagates from real sources down through arid interiors. Desert-born rivers still
        // die - nothing feeds them.
        for (int oi = orderSize - 1; oi >= 0; oi--) {
            int idx = order[oi];
            if (!candidate[idx]) continue;
            int down = downstream[idx];
            if (down < 0 || candidate[down]) continue;
            int r = down / width;
            int c = down - r * width;
            float relaxed = RILL_FLOW / density.sample(r, c);
            if (elevation[down] > SEA_LEVEL_METERS && accumulation[down] >= relaxed) {
                candidate[down] = true;
                if (downstream[down] >= 0) {
                    // The newly fed cell is now a live upstream for its own downstream neighbour.
                    hasCandidateUpstream[downstream[down]] = true;
                }
            }
        }
        if (!blockLowSources) return candidate;

        boolean[] visible = new boolean[n];
        HydrologyParallel.forEachIndex(0, n, idx -> {
            if (!candidate[idx]) return;
            int r = idx / width;
            int c = idx - r * width;
            boolean borderContinuation = r <= 1 || c <= 1 || r >= height - 2 || c >= width - 2;
            boolean source = !hasCandidateUpstream[idx];
            if (borderContinuation || (source && elevation[idx] >= minimumSourceElevationM)) {
                visible[idx] = true;
            }
        });
        // Priority-flood order reversed runs from headwaters toward outlets.
        for (int oi = orderSize - 1; oi >= 0; oi--) {
            int idx = order[oi];
            if (!visible[idx]) continue;
            int down = downstream[idx];
            if (down >= 0 && candidate[down]) visible[down] = true;
        }
        return visible;
    }

    /**
     * Whether a filled depression reads as standing water is a property of the whole water body,
     * not of its individual cells, so the throughflow and depth tests are applied per body.
     *
     * <p>Judging each cell on its own accumulation used to cut lakes into straight-edged stripes.
     * A lake surface is exactly flat by construction, and drainage across a flat is decided by
     * the priority flood's tie-break, which is the cell index -- so every cell in the lake routes
     * along its row to the outlet, and accumulation piles into one dead-straight band. Gating on
     * that made the band full-depth water and left the rest of the lake at 0.35x depth or, in
     * margins shallower than {@code 3 m}, dropped it from the water mask entirely.
     */
    private static WaterBodies rasterizeLakes(float[] elevation, float[] filledSurface, float[] accumulation,
                                       int[] downstream, int[] order, int orderSize,
                                       float[] lake, float[] load, float[] waterSurface,
                                       int height, int width, float pixelSizeM) {
        WaterBodies bodies = groupWaterBodies(elevation, filledSurface, accumulation,
                downstream, order, orderSize);
        float metres = Math.max(1.0f, pixelSizeM);
        float cellAreaM2 = metres * metres;
        float scale = WorldPipelineModelConfig.nativeResolution() / metres; // [长期记忆: 079] 湖盆按格帽换算乘子
        int bodyCount = bodies.maxDepth.length;
        boolean[] keep = new boolean[bodyCount];
        float[] bowlBlocks = new float[bodyCount];
        float[] bowlRadiusPx = new float[bodyCount];
        for (int body = 0; body < bodyCount; body++) {
            float flowGate = clamp01(bodies.throughflow[body] / MIN_VISIBLE_FLOW);
            float maxDepth = bodies.maxDepth[body];
            if (flowGate <= 0.05f && maxDepth < 3.0f) continue;
            // Small, shallow and not river-fed: a puddle the fill found, not a lake.
            if (flowGate <= LAKE_PUDDLE_FLOW_GATE && maxDepth < LAKE_PUDDLE_DEPTH_M
                    && bodies.cellCount[body] * cellAreaM2 < LAKE_PUDDLE_AREA_M2) continue;
            keep[body] = true;
            bowlBlocks[body] = Math.max(LAKE_BOWL_MIN_BLOCKS * scale, Math.min(LAKE_BOWL_MAX_BLOCKS * scale,
                    LAKE_BOWL_DEPTH_FRACTION * maxDepth / metres));
            bowlRadiusPx[body] = Math.max(LAKE_BOWL_MIN_RADIUS_PX * scale, Math.min(LAKE_BOWL_MAX_RADIUS_PX * scale,
                    LAKE_BOWL_RADIUS_FRACTION * (float) Math.sqrt(bodies.cellCount[body])));
        }
        int[] shoreDistance = shoreDistance(bodies.bodyOf, keep, elevation, filledSurface, height, width);
        HydrologyParallel.forEachIndex(0, elevation.length, idx -> {
            if (elevation[idx] <= SEA_LEVEL_METERS) return;
            float depth = filledSurface[idx] - elevation[idx];
            if (depth < LAKE_MIN_DEPTH_M) return;
            int body = bodies.bodyOf[idx];
            if (body < 0 || !keep[body]) return;
            float flowGate = clamp01(bodies.throughflow[body] / MIN_VISIBLE_FLOW);
            // The natural fill depth, plus a bowl that ramps in from the shore.
            float shore = smoothstep(clamp01(shoreDistance[idx] / bowlRadiusPx[body]));
            lake[idx] = depth * (0.35f + 0.65f * flowGate) + bowlBlocks[body] * metres * shore;
            load[idx] = Math.max(load[idx], flowGate);
            waterSurface[idx] = filledSurface[idx];
        });
        return bodies; // [v37-pond-breach] body map handed to the stamping phase and the breach pass
    }

    /**
     * Chebyshev distance, in cells, from every standing-water cell of a kept body to the nearest
     * cell that is not standing water; 0 elsewhere. One multi-source BFS over the lake cells.
     */
    private static int[] shoreDistance(int[] bodyOf, boolean[] keep, float[] elevation, float[] filledSurface,
                                       int height, int width) {
        int n = height * width;
        int[] distance = new int[n];
        int[] queue = new int[n];
        int head = 0, tail = 0;
        for (int idx = 0; idx < n; idx++) {
            int body = bodyOf[idx];
            boolean wet = body >= 0 && keep[body] && filledSurface[idx] - elevation[idx] >= LAKE_MIN_DEPTH_M;
            if (!wet) continue;
            int r = idx / width, c = idx - r * width;
            boolean shore = r == 0 || c == 0 || r == height - 1 || c == width - 1;
            for (int k = 0; k < 8 && !shore; k++) {
                int nb = (r + DR[k]) * width + (c + DC[k]);
                int nbBody = bodyOf[nb];
                shore = nbBody < 0 || !keep[nbBody] || filledSurface[nb] - elevation[nb] < LAKE_MIN_DEPTH_M;
            }
            distance[idx] = shore ? 1 : Integer.MAX_VALUE;
            if (shore) queue[tail++] = idx;
        }
        while (head < tail) {
            int idx = queue[head++];
            int r = idx / width, c = idx - r * width;
            int next = distance[idx] + 1;
            for (int k = 0; k < 8; k++) {
                int nr = r + DR[k], nc = c + DC[k];
                if (nr < 0 || nr >= height || nc < 0 || nc >= width) continue;
                int nb = nr * width + nc;
                if (distance[nb] == Integer.MAX_VALUE) {
                    distance[nb] = next;
                    queue[tail++] = nb;
                }
            }
        }
        return distance;
    }

    /**
     * Connected bodies of standing water, with the flow and depth each one is judged by.
     *
     * @param bodyOf     per cell: body id, or -1 for a cell that is not under standing water
     * @param throughflow per body: the accumulation reaching its outlet
     * @param maxDepth   per body: its deepest point
     */
    private record WaterBodies(int[] bodyOf, float[] throughflow, float[] maxDepth, int[] cellCount) {}

    /**
     * Groups submerged cells into water bodies in two linear passes over the flood order, with no
     * separate connected-component search: the flood spreads into a depression from its outlet, so
     * a submerged cell's {@code downstream} is either another cell of the same body (identical
     * filled surface, since one depression fills to exactly one spill value) or the body's exit.
     * Walking {@code order} outlets-first therefore always sees a cell's downstream already
     * labelled.
     */
    private static WaterBodies groupWaterBodies(float[] elevation, float[] filledSurface,
                                                float[] accumulation, int[] downstream,
                                                int[] order, int orderSize) {
        int n = elevation.length;
        int[] bodyOf = new int[n];
        Arrays.fill(bodyOf, -1);
        int bodyCount = 0;
        for (int oi = 0; oi < orderSize; oi++) {
            int idx = order[oi];
            if (elevation[idx] <= SEA_LEVEL_METERS || filledSurface[idx] <= elevation[idx]) continue;
            int down = downstream[idx];
            int downBody = down >= 0 ? bodyOf[down] : -1;
            bodyOf[idx] = (downBody >= 0 && filledSurface[down] == filledSurface[idx])
                    ? downBody
                    : bodyCount++;
        }

        float[] throughflow = new float[bodyCount];
        float[] maxDepth = new float[bodyCount];
        int[] cellCount = new int[bodyCount];
        for (int idx = 0; idx < n; idx++) {
            int body = bodyOf[idx];
            if (body < 0) continue;
            if (accumulation[idx] > throughflow[body]) throughflow[body] = accumulation[idx];
            float depth = filledSurface[idx] - elevation[idx];
            if (depth > maxDepth[body]) maxDepth[body] = depth;
            cellCount[body]++;
        }
        return new WaterBodies(bodyOf, throughflow, maxDepth, cellCount);
    }

    /** Ascending cell indexes of the visible channel network, so passes can skip empty terrain. */
    private static int[] collectVisibleCells(boolean[] visible, int n) {
        int count = 0;
        for (int idx = 0; idx < n; idx++) {
            if (visible[idx]) count++;
        }
        int[] cells = new int[count];
        int at = 0;
        for (int idx = 0; idx < n && at < count; idx++) {
            if (visible[idx]) cells[at++] = idx;
        }
        return cells;
    }

    private static void rasterizeHermiteChannels(long seed, int i0, int j0,
                                                float[] elevation, float[] valleyReference, PriorityFlood flood,
                                                float[] accumulation, boolean[] visible, float[] lake,
                                                float[] profile, float[] load, float[] waterSurface,
                                                float[] valleyInfluence, float[] depthBoost, float[] channelRadius,
                                                float[] channelDepth, float[] riverSurfaceMin,
                                                int height, int width, float pixelSizeM) {
        int n = height * width;
        float[] surface = flood.filledSurface;
        int[] downstream = flood.downstream;
        long t0 = System.nanoTime();
        // A tile has millions of cells but only thousands of channel cells, so every pass here
        // walks the channel list instead of the grid; the grid-shaped arrays stay, since
        // upstream/downstream links are cell indexes.
        int[] channelCells = collectVisibleCells(visible, n);
        float[] radius = new float[n];
        // [river-redo] river.width_exaggeration is read once per window here, not once per cell.
        // [v22-display-k 2026-12-09] K no longer enters radiusPixels (the physics); it is threaded to the
        // stamping entry as a display gain on the footprint only (depth stays physical).
        float widthExaggeration = TerrainDiffusionConfig.riverWidthExaggeration();
        // [v31] bank-asymmetry parameters hoisted once per window: stampChannelPoint runs
        // per 0.2 px sample and Properties getters are synchronized, so the four values
        // must not be re-read per disk (the v28 comment in shapeReaches covers the same).
        BankAsymmetry banks = new BankAsymmetry(
                TerrainDiffusionConfig.bankOuterFraction(),
                TerrainDiffusionConfig.bankOuterWavelengthWidths(),
                TerrainDiffusionConfig.bankInnerFraction(),
                TerrainDiffusionConfig.bankInnerWavelengthWidths(),
                TerrainDiffusionConfig.meanderMinWavelengthPx());
        float metres = Math.max(1.0f, pixelSizeM);
        HydrologyParallel.forEachTask(channelCells.length, position -> {
            int idx = channelCells[position];
            // [river-redo] width comes out of the physical law directly in metres-per-block;
            // the s1-grid pixel budget and its scale multiplier are gone at the river-channel sites.
            radius[idx] = radiusPixels(accumulation[idx], elevation[idx], metres); // [v22-display-k] physics only; K threaded to stamping
        });
        long t1 = System.nanoTime();
        ReachShape shape = shapeReaches(seed, i0, j0, valleyReference, downstream, accumulation, visible,
                channelCells, radius, widthExaggeration, height, width, pixelSizeM);
        long t2 = System.nanoTime();
        // [river-redo] single source of truth for channel depth: computed once from the confined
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
        // [v40-braided-weave] weaving config hoisted once per window (synchronized Properties
        // lookups, the v28/v38 pattern). The gate field carries channelDepths' gate out for the
        // budget and weave passes below; null = weaving off, bit-identical v39.
        final int braidedThreads = TerrainDiffusionConfig.braidedThreads();
        final float[] braidedGateField = braidedThreads > 1 ? new float[n] : null;
        float[] depth = channelDepths(profile0, downstream, dominantUpstream, accumulation, channelCells,
                shape.radius, shape.depthBoost, visible, lake, stepCap, halfBaselineM, width, pixelSizeM, widthExaggeration,
                braidedGateField); // [v37-depth-reach-smooth] K joins for the window scale // [v40-braided-weave] gate out for budget+weave
        long t2b = System.nanoTime();
        // [v25-calibration 2026-12-10] depth-chain stats for field calibration (logChannelCalibration).
        logChannelCalibration(j0, i0, channelCells, accumulation, profile0, downstream, dominantUpstream,
                visible, lake, stepCap, halfBaselineM, shape.radius, shape.depthBoost, depth, width, pixelSizeM);
        // [v40-braided-weave 2026-12-24] Pass 1 of 2: the valley-bottom budget. It cannot live
        // inside shapeReaches - the gate's calibrated domain is reachSlope on the P0 profile, and
        // P0 itself depends on shapeReaches output - so channelDepths persisted the gate above and
        // this pass reads it here, after the fact. threads <= 1 keeps the field null and every
        // call below on the v39 path, bit-identical.
        final BraidedField braided;
        if (braidedThreads > 1) {
            float[][] braidBudgets = braidedBudgets(braidedGateField, channelCells, downstream, accumulation,
                    visible, shape, valleyReference, TerrainDiffusionConfig.braidedBeltFractionMin(),
                    height, width, pixelSizeM, widthExaggeration);
            braided = new BraidedField(braidedGateField, braidBudgets[0], braidBudgets[1], braidedThreads,
                    TerrainDiffusionConfig.braidedThreadSwayFraction(),
                    TerrainDiffusionConfig.braidedThreadWavelengthWidths(),
                    TerrainDiffusionConfig.meanderMinWavelengthPx());
        } else {
            braided = null;
        }
        long t2c = System.nanoTime();
        // P1: real water levels - freeboard restored from the baseline slope's depth.
        float[] level = solveWaterLevels(surface, valleyReference, downstream, flood.order, flood.orderSize,
                visible, lake, channelCells, shape, depth, height, width, pixelSizeM, 1.0f);
        long t3 = System.nanoTime();
        CenterlineGeometry geometry = smoothCenterlineGeometry(
                seed, i0, j0, surface, downstream, accumulation, visible, channelCells,
                shape.offsetRow, shape.offsetCol, height, width, pixelSizeM);
        long t4 = System.nanoTime();
        // [v34-centerline-spline] position-layer centreline smoothing - the fan-seam root fix
        // (lab26/30/31/32): the D8 lattice folds the true valley line into ~35 px direction
        // runs; the v30 3-pass kernel rounds the 1-cell Bresenham zigzag but the run-scale
        // fold passes straight through, and the stamped shoreline reproduces it as fan lobes.
        // Runs after the 3-pass kernel and before C2, whose Hermite replays then read a
        // smooth centreline. Tangents are re-derived from the smoothed positions inside the
        // pass. (v35 removes the v33 tangent-smoothing pass entirely; this re-derivation is
        // the sole tangent source from C2's replays onward.)
        smoothCenterlineSpline(geometry, downstream, accumulation, visible, channelCells,
                shape.offsetRow, shape.offsetCol, shape.radius, widthExaggeration,
                height, width, n);
        long t4a = System.nanoTime();
        // [v32-tributary-merge] C2 (lab18 v4/v5): re-shape parallel-band confluences - the
        // display centreline only - onto an oblique Hermite entry, before stamping reads it.
        // Physical chain (flow, accumulation, water levels, depth) untouched; config 0 disables.
        reshapeTributaryApproach(geometry, downstream, accumulation, visible, lake, channelCells,
                height, width);
        long t4b = System.nanoTime();
        // [river-redo] belt-and-suspenders: channel cells carry their confined radius even before
        // stamping merges the per-disk values (stamping below max-merges to the same number).
        for (int position = 0; position < channelCells.length; position++) {
            // [v40-braided-weave] gate-positive cells skip the belt-and-suspenders pre-copy: the
            // woven stamps below max-merge the per-thread values, and the pre-copy would pin the
            // mother trunk line as a deep scar down the middle of the braid plain. Cells no
            // thread stamps keep channelDepth 0 - dry bars, the carver profile gate skips them.
            // Gate-off cells keep the v39 pre-copy exactly.
            if (braided != null && braided.gate()[channelCells[position]] > 0.0f) continue;
            channelRadius[channelCells[position]] = shape.radius[channelCells[position]];
            channelDepth[channelCells[position]] = depth[channelCells[position]]; // same belt-and-suspenders for depth
        }
        Object[] channelLocks = null;
        if (HydrologyParallel.isEnabled()) {
            channelLocks = new Object[CHANNEL_LOCK_COUNT];
            for (int index = 0; index < channelLocks.length; index++) {
                channelLocks[index] = new Object();
            }
        }
        Object[] locks = channelLocks;
        HydrologyParallel.forEachTask(channelCells.length, position -> rasterizeChannelSegment(
                channelCells[position], level, downstream, accumulation, visible, shape.radius, shape.depthBoost,
                depth, geometry, profile, load, waterSurface, valleyInfluence, depthBoost, channelRadius, channelDepth, riverSurfaceMin,
                widthExaggeration, height, width, locks, seed, i0, j0, banks, braided, pixelSizeM)); // [v40-braided-weave] weave fields + metres
        long t5 = System.nanoTime();
        int visibleCount = channelCells.length;
        LOG.info("FluvialRiverNetwork.rasterizeHermiteChannels ({}, {}) n={} visible={} phases (ms): "
                        + "radius={} reachShape={} p0Levels={} reachDepth={} braidBudgets={} waterLevels={} centerlineGeometry={} "
                        + "centerlineSpline={} tributaryReshape={} stampChannels={} total={}",
                j0, i0, n, visibleCount, millis(t0, t1), millis(t1, t2), millis(t2, t2a), millis(t2a, t2b), millis(t2b, t2c),
                millis(t2c, t3), millis(t3, t4), millis(t4, t4a), millis(t4a, t4b), millis(t4b, t5),
                millis(t0, t5));
    }

    /** Per channel cell: confined radius, depth boost, and the meander offset of its centre.
     *  [v40-braided-weave] floorPx also rides out: the smoothed valley-floor width (channel-position
     *  indexed), feeding the braid budget pass. */
    private record ReachShape(float[] radius, float[] depthBoost, float[] offsetRow, float[] offsetCol,
                              float[] tangentRow, float[] tangentCol, float[] load, float[] floorPx) { // [v40-braided-weave] floorPx joins the record (channel-position indexed)
        float loadOf(int idx) {
            return load[idx];
        }
    }

    /**
     * Measures each reach's valley and shapes the channel to it.
     *
     * <p>Width: a channel is allowed at most {@link #CONFINEMENT_FRACTION} of its valley floor,
     * the run of ground on either side of it that stays within {@link #VALLEY_FLOOR_RISE_M} of
     * the channel; the width it loses comes back as depth. Rivers stop being wider than the
     * gorge they sit in, and gorges get correspondingly deep.</p>
     *
     * <p>Meanders: wavelength follows Leopold scaling (lambda = river.meander_wavelength_widths x W)
     * and amplitude is min(river.meander_amplitude_widths x W, river.meander_valley_fraction x valley
     * floor), capped in physical metres before the display K stretch. The centre is pushed
     * perpendicular by one value-noise walk at that wavelength - keyed by world position, so a reach
     * shared by two analysis windows offsets the same way in both - then walked cell by cell and
     * cut where the ground climbs {@link #MEANDER_CLIMB_M}: floodplain rivers wind, canyon rivers
     * stay put. Wavelengths below river.meander_min_wavelength_px pixels run straight.</p>
     */
    private static ReachShape shapeReaches(long seed, int i0, int j0, float[] reference, int[] downstream,
                                           float[] accumulation, boolean[] visible, int[] channelCells,
                                           float[] radius, float widthExaggeration, int height, int width, float pixelSizeM) {
        int n = height * width;
        int count = channelCells.length;
        float metres = Math.max(1.0f, pixelSizeM);
        int tangentSteps = Math.max(2, Math.min(24, Math.round(TANGENT_REACH_M / metres)));
        // [river-redo] scale hoist removed: the confinement floor converts via metres directly.
        int scanPx = Math.max(2, Math.min(48, Math.round(VALLEY_FLOOR_SCAN_M / metres)));

        // Everything below is indexed by channel position, and the reach links are position
        // links, so along-reach smoothing walks short arrays rather than the grid.
        int[] positionOf = new int[n];
        Arrays.fill(positionOf, -1);
        for (int position = 0; position < count; position++) positionOf[channelCells[position]] = position;
        int[] downPosition = new int[count];
        int[] upPosition = new int[count];
        Arrays.fill(upPosition, -1);
        for (int position = 0; position < count; position++) {
            int idx = channelCells[position];
            int down = downstream[idx];
            int downPos = down >= 0 && visible[down] ? positionOf[down] : -1;
            downPosition[position] = downPos;
            if (downPos >= 0) {
                int current = upPosition[downPos];
                if (current < 0 || accumulation[idx] > accumulation[channelCells[current]]) {
                    upPosition[downPos] = position;
                }
            }
        }

        float[] tangentR = new float[count];
        float[] tangentC = new float[count];
        float[] floorRaw = new float[count];
        // [v38-steep-straight] local reach slope (height drop / walked chain length) feeding the de-meander gate
        float[] slope = new float[count];
        HydrologyParallel.forEachTask(count, position -> {
            int idx = channelCells[position];
            int row = idx / width;
            int col = idx - row * width;
            // Flow direction from the cell a few reaches downstream, or from upstream at an outlet.
            int target = idx;
            int steps = 0;
            // [v38-steep-straight] euclidean chain length for the local slope; each D8 hop is 1 or sqrt(2) pixels
            float walkedM = 0.0f;
            while (steps < tangentSteps) {
                int next = downstream[target];
                if (next < 0 || !visible[next]) break;
                int hopR = (next / width) - (target / width);
                int hopC = (next - (next / width) * width) - (target - (target / width) * width);
                walkedM += (float) Math.sqrt(hopR * hopR + hopC * hopC) * metres;
                target = next;
                steps++;
            }
            float dr;
            float dc;
            if (steps == 0) {
                dr = 0.0f;
                dc = 0.0f;
                for (int k = 0; k < 8; k++) {
                    int nr = row + DR[k];
                    int nc = col + DC[k];
                    if (nr < 0 || nr >= height || nc < 0 || nc >= width) continue;
                    int neighbour = nr * width + nc;
                    if (visible[neighbour] && downstream[neighbour] == idx) {
                        dr = -DR[k];
                        dc = -DC[k];
                        break;
                    }
                }
                if (dr == 0.0f && dc == 0.0f) dr = 1.0f;
            } else {
                int targetRow = target / width;
                dr = targetRow - row;
                dc = (target - targetRow * width) - col;
            }
            float inverse = invLength(dr, dc);
            tangentR[position] = dr * inverse;
            tangentC[position] = dc * inverse;
            float perpRow = -tangentC[position];
            float perpCol = tangentR[position];
            float centreRow = row + 0.5f;
            float centreCol = col + 0.5f;
            float ground = reference[idx];
            int left = scanValleySide(reference, centreRow, centreCol, -perpRow, -perpCol, ground,
                    VALLEY_FLOOR_RISE_M, scanPx, height, width);
            int right = scanValleySide(reference, centreRow, centreCol, perpRow, perpCol, ground,
                    VALLEY_FLOOR_RISE_M, scanPx, height, width);
            floorRaw[position] = 1.0f + left + right;
            // [v38-steep-straight] local slope from the walked chain, clamped non-negative; an outlet cell
            // with no downstream walk keeps slope 0, which the gate reads as flat (gate 1, no change)
            slope[position] = steps > 0
                    ? Math.max(0.0f, (reference[idx] - reference[target]) / Math.max(walkedM, metres))
                    : 0.0f;
        });

        // A valley's width is a property of the reach, not of one cell's scan.
        float[] floorPx = smoothAlongReach(floorRaw, upPosition, downPosition, 5);

        float[] confined = new float[n];
        float[] boost = new float[n];
        float[] loadOut = new float[n];
        float[] offset = new float[count];
        // [v28-meander-spectrum] meander config is read once per shaping pass, not per channel
        // cell: the config getters are synchronized Properties lookups, and this loop runs per cell.
        float meanderLambdaWidths = TerrainDiffusionConfig.meanderWavelengthWidths();
        float meanderAmpWidths = TerrainDiffusionConfig.meanderAmplitudeWidths();
        float meanderValleyFraction = TerrainDiffusionConfig.meanderValleyFraction();
        int meanderMinWavelengthPx = TerrainDiffusionConfig.meanderMinWavelengthPx();
        // [v31-three-freedom] second curvature band + width modulation configs, hoisted
        // once per shaping pass like the v28 quartet above (synchronized Properties
        // lookups; this loop runs per channel cell).
        float meanderSecondLambdaWidths = TerrainDiffusionConfig.meanderSecondWavelengthWidths();
        float meanderSecondAmpWidths = TerrainDiffusionConfig.meanderSecondAmplitudeWidths();
        float widthModulationFraction = TerrainDiffusionConfig.riverWidthModulationFraction();
        float widthModulationLambdaWidths = TerrainDiffusionConfig.riverWidthModulationWavelengthWidths();
        // [v38-steep-straight] de-meander gate config, hoisted once per pass like the quartet above
        // (synchronized Properties lookups; the loop below runs per channel cell).
        boolean meanderGateEnabled = TerrainDiffusionConfig.meanderGateEnabled();
        float meanderGateSlopeLow = TerrainDiffusionConfig.meanderGateSlopeLow();
        float meanderGateSlopeHigh = TerrainDiffusionConfig.meanderGateSlopeHigh();
        float meanderGateFlowExp = TerrainDiffusionConfig.meanderGateFlowExp();
        // [v38] the log-space smoothstep needs a strictly positive low bound; a configured 0 clamps here
        float meanderGateLowPositive = Math.max(meanderGateSlopeLow, 1e-6f);
        HydrologyParallel.forEachTask(count, position -> {
            int idx = channelCells[position];
            loadOut[idx] = normalizedLoad(accumulation[idx]);
            float wanted = radius[idx];
            // [v31-three-freedom] along-reach width modulation: real bankfull width wanders
            // ~+-15% at ~7 W because bed material and bank resistance vary locally. The
            // multiplier applies to the wanted radius *before* the confinement clamp, so
            // confined trunks stay clamped (their modulation dies at the valley wall) while
            // floodplain rivers keep the full wander. The grid gate mirrors the meander gate:
            // a wavelength under river.meander_min_wavelength_px cannot be resolved, so
            // small streams stay honestly uniform. Lambda carries display K like the v28
            // meander law so the wander keeps its proportions under magnification.
            float widthModLambdaPx = widthModulationLambdaWidths * 2.0f * wanted * widthExaggeration;
            if (widthModulationFraction > 0.0f && widthModLambdaPx >= meanderMinWavelengthPx) {
                wanted *= 1.0f + widthModulationFraction * smoothValueNoise(seed ^ 0x2545F4914FL,
                        i0 + (idx / width) + 0.5f, j0 + (idx % width) + 0.5f, widthModLambdaPx);
            }
            float allowed = Math.max(MIN_CHANNEL_RADIUS_M / metres, 0.5f * CONFINEMENT_FRACTION * floorPx[position]); // [river-redo] physical floor / metres; floorPx still rides grid semantics
            float used = Math.min(wanted, allowed);
            confined[idx] = used;
            boost[idx] = Math.min(MAX_CONFINEMENT_DEPTH_BOOST, (float) Math.sqrt(wanted / Math.max(used, 1e-3f)));

            // [v28-meander-spectrum 2026-12-11] meander shape rebuilt on two physical laws:
            // wavelength lambda = meanderWavelengthWidths x W (Leopold scaling, config
            // river.meander_wavelength_widths), amplitude A = min(meanderAmplitudeWidths x W,
            // meanderValleyFraction x valley floor) (config river.meander_amplitude_widths /
            // river.meander_valley_fraction). At A = 1.6 W the bend radius R = lambda^2 / (4 pi^2 A)
            // ~= 2 W and sinuosity ~= 1.36, both inside the natural range. The old design welded
            // lambda = 5.75 x A, so when the valley cap clamped A the wavelength shrank with it
            // (real rivers keep lambda and lose amplitude instead), and every confined trunk
            // meandered with a bend radius below its own width - the "colon" symptom.
            // v27 cap-before-K order keeps the physical-belt semantics; the five fixed noise
            // bands and their log-blended mixture are retired with the old law.
            int row = idx / width;
            int col = idx - row * width;
            float widthM = 2.0f * used * metres;
            // [v38-steep-straight] de-meander gate: real mountain streams (steep + small) run straight or
            // faintly curved (Lazarus & Constantine 2013: sinuosity falls as slope dominates); the gate fades
            // both bands' amplitude while the Leopold wavelength lambda = 11 W stays untouched (a smaller
            // amplitude bends the radius R = lambda^2 / (4 pi^2 A) gentler, straightening the reach). The axis
            // slope x accumulation^-exp reserves steep-big rivers for the braided discriminator (same axis).
            // Log-space smoothstep between low and high. Identity escapes: the gate disabled, degenerate
            // bounds (low >= high), or a flat reach all read as gate 1 - bit-identical v37; flow_exp 0
            // collapses the axis to pure slope (the gate stays, it just stops separating big from small).
            float meanderGate = 1.0f;
            if (meanderGateEnabled && meanderGateSlopeLow < meanderGateSlopeHigh) {
                float axis = slope[position] * (float) Math.pow(Math.max(1.0f, accumulation[idx]), -meanderGateFlowExp);
                if (axis >= meanderGateSlopeHigh) {
                    meanderGate = 0.0f;
                } else if (axis > meanderGateLowPositive) {
                    float t = (float) (Math.log(axis / meanderGateLowPositive) / Math.log(meanderGateSlopeHigh / meanderGateLowPositive));
                    meanderGate = 1.0f - t * t * (3.0f - 2.0f * t);
                }
            }
            float physicalAmpM = Math.min(
                    meanderAmpWidths * widthM,
                    meanderValleyFraction * floorPx[position] * metres) * meanderGate;
            float amplitudeM = physicalAmpM * widthExaggeration;
            float offsetPx = 0.0f;
            // Grid resolvability gate: a wavelength shorter than river.meander_min_wavelength_px
            // pixels cannot be drawn on this grid, so the reach runs straight - small streams
            // stay honest instead of aliasing into wriggle. With lambda following W the gate
            // adapts automatically to every world scale.
            float wavelengthPx = meanderLambdaWidths * widthM * widthExaggeration / metres;
            if (amplitudeM > 0.5f * metres && wavelengthPx >= meanderMinWavelengthPx) {
                // Direct per-reach sampling: lambda varies slowly along the reach (W follows the
                // slow A^0.4 width law), so u = pos / lambda walks the same smooth value-noise
                // lattice in both analysis windows - seamless and cross-window deterministic, the
                // W-invariance the old band mix relied on, now without the band table.
                offsetPx = (amplitudeM / metres) * smoothValueNoise(seed,
                        i0 + row + 0.5f, j0 + col + 0.5f, wavelengthPx);
            }
            // [v31-three-freedom] curvature spectrum second band: a shorter wavelength
            // (config river.meander_second_wavelength_widths x W) rides the same perpendicular
            // offset chain, adding the mid-frequency curvature the single Leopold band cannot
            // show inside one window. Its own seed keeps the noise lattice independent of the
            // main band; the combined offset then passes the same climb gate and along-reach
            // easing below.
            // [v32-band2-valley-cap 2026-12-12] the second band shares the main band's valley
            // budget instead of bypassing it: the Leopold band takes its
            // min(ampWidths x W, valleyFraction x valley) share first (physicalAmpM above),
            // and this band gets only the remainder, up to its own physical amplitude. A
            // narrow valley lets the main band consume the whole budget, so this band goes
            // to zero there -- confined trunks stay honest by budget, not by the wall gate
            // alone (the uncapped band produced wall-hugging hairpins on valley rivers: the
            // varicose-vein symptom). Wide floodplains keep the full second band.
            float valleyBudgetM = meanderValleyFraction * floorPx[position] * metres;
            // [v38-steep-straight] the second band shares the gate, so the two bands keep a constant energy
            // ratio while the whole belt fades to zero on steep reaches.
            float secondPhysicalM = Math.min(meanderSecondAmpWidths * widthM,
                    Math.max(0.0f, valleyBudgetM - physicalAmpM)) * meanderGate;
            float secondAmpM = secondPhysicalM * widthExaggeration;
            float secondLambdaPx = meanderSecondLambdaWidths * widthM * widthExaggeration / metres;
            if (secondAmpM > 0.5f * metres && secondLambdaPx >= meanderMinWavelengthPx) {
                offsetPx += (secondAmpM / metres) * smoothValueNoise(seed ^ 0x5DEECE66DL,
                        i0 + row + 0.5f, j0 + col + 0.5f, secondLambdaPx);
            }
            // Walk the offset and stop where the valley side rises.
            float perpRow = -tangentC[position];
            float perpCol = tangentR[position];
            float sign = offsetPx < 0.0f ? -1.0f : 1.0f;
            // [v29-display-climb 2026-12-11] the climb gate scales into display space with the offset it
            // bounds: the demanded amplitude above is physicalAmpM x widthExaggeration, so the wall that
            // stops it must be K-times higher. A physical-only 3 m gate cut every display river's
            // kilometre-scale demand back to the valley floor - the 'no visible effect' root cause,
            // common to v26/v27/v28, which fixed lambda/amplitude but never this gate. K=1: identical.
            int reach = scanValleySide(reference, row + 0.5f, col + 0.5f, sign * perpRow, sign * perpCol,
                    reference[idx], MEANDER_CLIMB_M * widthExaggeration, (int) Math.floor(Math.abs(offsetPx)), height, width);
            offset[position] = sign * Math.min(Math.abs(offsetPx), reach);
        });
        // Where the valley wall cut an offset short, its neighbours along the reach ease into it
        // instead of the centreline jumping between cells.
        float[] eased = smoothAlongReach(offset, upPosition, downPosition, 4);
        float[] offsetRow = new float[n];
        float[] offsetCol = new float[n];
        float[] tangentRow = new float[n];
        float[] tangentCol = new float[n];
        for (int position = 0; position < count; position++) {
            int idx = channelCells[position];
            tangentRow[idx] = tangentR[position];
            tangentCol[idx] = tangentC[position];
            offsetRow[idx] = -tangentC[position] * eased[position];
            offsetCol[idx] = tangentR[position] * eased[position];
        }
        return new ReachShape(confined, boost, offsetRow, offsetCol, tangentRow, tangentCol, loadOut, floorPx); // [v40-braided-weave] floorPx out for the budget pass
    }

    /** {@code passes} rounds of 0.5 self / 0.25 up / 0.25 down along the reach links. */
    private static float[] smoothAlongReach(float[] values, int[] upPosition, int[] downPosition, int passes) {
        int count = values.length;
        float[] current = values.clone();
        float[] next = new float[count];
        for (int pass = 0; pass < passes; pass++) {
            for (int position = 0; position < count; position++) {
                float self = current[position];
                float up = upPosition[position] >= 0 ? current[upPosition[position]] : self;
                float down = downPosition[position] >= 0 ? current[downPosition[position]] : self;
                next[position] = 0.5f * self + 0.25f * up + 0.25f * down;
            }
            float[] swap = current;
            current = next;
            next = swap;
        }
        return current;
    }

    /**
     * Steps from a centre along a direction, one pixel at a time, and returns how many steps the
     * ground stays within {@code rise} of {@code ground} (at most {@code maxSteps}); the window
     * edge counts as a stop.
     */
    private static int scanValleySide(float[] reference, float centreRow, float centreCol,
                                      float dirRow, float dirCol, float ground, float rise,
                                      int maxSteps, int height, int width) {
        int steps = 0;
        for (int step = 1; step <= maxSteps; step++) {
            int r = (int) Math.floor(centreRow + dirRow * step);
            int c = (int) Math.floor(centreCol + dirCol * step);
            if (r < 0 || r >= height || c < 0 || c >= width) break;
            if (reference[r * width + c] - ground > rise) break;
            steps = step;
        }
        return steps;
    }

    /**
     * The water surface of every channel cell.
     *
     * <p>The flood's filled surface puts water exactly at the ground of the channel cell, which
     * on a dithered surface is a staircase of the dither. Instead each reach's level is what its
     * banks can hold: the {@link #BANK_HOLD_QUANTILE} of the reference ground across the channel
     * (over {@link #BANK_HOLD_SPAN_RADII} radii either side of the meandered centre) minus a
     * freeboard that grows with the channel's depth, never above the filled surface. Levels are
     * then made non-increasing downstream and relaxed toward their neighbours for a few passes
     * so the longitudinal profile is continuous before it is snapped to blocks. Lake cells keep
     * the lake's spill level exactly.</p>
     *
     * <p>[v35-profile-first 2026-12-18] freeboardScale = 0 solves the freeboard-free
     * profile (P0) the reach-baseline slope is measured on; depth is null there and the
     * bank hold stands as-is. The full pass keeps its behaviour at freeboardScale = 1.</p>
     */
    private static float[] solveWaterLevels(float[] surface, float[] reference, int[] downstream,
                                            int[] order, int orderSize, boolean[] visible, float[] lake,
                                            int[] channelCells, ReachShape shape, float[] depth,
                                            int height, int width, float pixelSizeM, float freeboardScale) {
        int n = height * width;
        float metres = Math.max(1.0f, pixelSizeM);
        float[] level = new float[n];
        float[] ceiling = new float[n];
        Arrays.fill(level, Float.NaN);
        HydrologyParallel.forEachTask(channelCells.length, position -> {
            int idx = channelCells[position];
            if (lake[idx] > 0.0f) {
                level[idx] = surface[idx];
                ceiling[idx] = surface[idx];
                return;
            }
            int row = idx / width;
            int col = idx - row * width;
            float centreRow = row + 0.5f + shape.offsetRow[idx];
            float centreCol = col + 0.5f + shape.offsetCol[idx];
            float perpRow = -shape.tangentCol[idx];
            float perpCol = shape.tangentRow[idx];
            // [v22-display-k] shape.radius is physical (K-free): bank-hold sampling spans the real channel,
            // not the display-magnified footprint.
            int span = Math.max(1, Math.round(BANK_HOLD_SPAN_RADII * shape.radius[idx]));
            float[] samples = new float[2 * span + 1];
            int count = 0;
            for (int step = -span; step <= span; step++) {
                int r = (int) Math.floor(centreRow + perpRow * step);
                int c = (int) Math.floor(centreCol + perpCol * step);
                if (r < 0 || r >= height || c < 0 || c >= width) continue;
                samples[count++] = reference[r * width + c];
            }
            if (count == 0) {
                level[idx] = surface[idx];
                ceiling[idx] = surface[idx];
                return;
            }
            Arrays.sort(samples, 0, count);
            float hold = samples[Math.min(count - 1, (int) Math.floor(BANK_HOLD_QUANTILE * (count - 1)))];
            // [river-redo] freeboard follows the channel depth computed once in channelDepths (the
            // old duplicate W/WIDTH_DEPTH_RATIO here had drifted from the carver's copy); the old
            // 0.5-block floor (15 m) over-trenched every stream shallower than that.
            // [v35-profile-first] the P0 pass (freeboardScale = 0) solves the freeboard-free
            // profile; depth is null there and the bank hold stands as-is.
            float freeboard = freeboardScale > 0.0f
                    ? Math.max(FREEBOARD_MIN_M, FREEBOARD_DEPTH_FRACTION * depth[idx])
                    : 0.0f;
            float held = hold - freeboard;
            float floor = Math.min(surface[idx], reference[idx]) - 1.5f * metres;
            float value = Math.min(surface[idx], Math.max(floor, held));
            level[idx] = value;
            ceiling[idx] = value;
        });
        enforceDownstreamLevels(level, downstream, order, orderSize, visible, lake);

        float[] upSum = new float[n];
        int[] upCount = new int[n];
        float[] next = new float[n];
        for (int pass = 0; pass < LEVEL_SMOOTHING_PASSES; pass++) {
            Arrays.fill(upSum, 0.0f);
            Arrays.fill(upCount, 0);
            for (int idx : channelCells) {
                int down = downstream[idx];
                if (down < 0 || !visible[down]) continue;
                upSum[down] += level[idx];
                upCount[down]++;
            }
            for (int idx : channelCells) {
                if (lake[idx] > 0.0f) {
                    next[idx] = level[idx];
                    continue;
                }
                int down = downstream[idx];
                float value = level[idx];
                float downValue = down >= 0 && visible[down] ? level[down] : value;
                float upValue = upCount[idx] > 0 ? upSum[idx] / upCount[idx] : value;
                float relaxed = 0.5f * value + 0.25f * downValue + 0.25f * upValue;
                next[idx] = Math.min(ceiling[idx], relaxed);
            }
            for (int idx : channelCells) level[idx] = next[idx];
            enforceDownstreamLevels(level, downstream, order, orderSize, visible, lake);
        }
        return level;
    }

    /** Walks the flood order upstream-first so no channel cell's level exceeds its upstream's. */
    private static void enforceDownstreamLevels(float[] level, int[] downstream, int[] order, int orderSize,
                                                boolean[] visible, float[] lake) {
        for (int position = orderSize - 1; position >= 0; position--) {
            int idx = order[position];
            if (!visible[idx]) continue;
            int down = downstream[idx];
            if (down < 0 || !visible[down] || lake[down] > 0.0f) continue;
            if (level[down] > level[idx]) level[down] = level[idx];
        }
    }

    private static void rasterizeChannelSegment(
            int idx, float[] surface, int[] downstream, float[] accumulation, boolean[] visible,
            float[] radius, float[] boost, float[] depth, CenterlineGeometry geometry, float[] profile, float[] load,
            float[] waterSurface, float[] valley, float[] depthBoost, float[] channelRadius, float[] channelDepth, float[] riverSurfaceMin,
            float widthExaggeration, int height, int width, Object[] locks,
            long seed, int i0, int j0, BankAsymmetry banks, BraidedField braided, float pixelSizeM) { // [v40-braided-weave] weave fields + metres for the thread radius floor
        if (!visible[idx]) return;
        int down = downstream[idx];
        if (down < 0 || !visible[down]) {
            // [v40-braided-weave] outlets weave too: a degenerate one-sample segment
            // (t = 0, no downstream lerp - weaveChannelSample reads the cell's own gate/budget).
            if (braided != null) {
                weaveChannelSample(geometry.row()[idx], geometry.col()[idx], surface[idx], accumulation[idx],
                        radius[idx], boost[idx], depth[idx], idx, -1, 0.0f, braided,
                        profile, load, waterSurface, valley, depthBoost, channelRadius, channelDepth, riverSurfaceMin,
                        widthExaggeration, pixelSizeM, height, width, locks,
                        seed, i0, j0, geometry.tangentRow()[idx], geometry.tangentCol()[idx], 0.0f, banks);
            } else {
                stampChannelPoint(geometry.row()[idx], geometry.col()[idx],
                        surface[idx], accumulation[idx], radius[idx], boost[idx], depth[idx], widthExaggeration,
                        profile, load, waterSurface, valley, depthBoost, channelRadius, channelDepth, riverSurfaceMin, height, width, locks,
                        seed, i0, j0, geometry.tangentRow()[idx], geometry.tangentCol()[idx], 0.0f, banks);
            }
            return;
        }

        float flow0 = accumulation[idx];
        float flow1 = accumulation[down];
        float downstreamSurface = Math.min(surface[idx], surface[down]);
        float distance = hypotFloat(
                geometry.row()[down] - geometry.row()[idx],
                geometry.col()[down] - geometry.col()[idx]);
        int samples = Math.max(1, (int) Math.ceil(distance / CHANNEL_SAMPLE_STEP_PX));
            // [v31] reach curvature sign for the bank test: cross of this cell tangent and
            // its downstream neighbour, projected on the left normal (the same perp
            // shapeReaches uses). curvatureCross = dt.n > 0 = left turn, centre of curvature
            // on the +n side; the outer (cut) bank is the side away from the centre.
            // Worked example: flow south (tR=1, tC=0) bending east (left turn, cross=+1):
            // centre on the east side, inner bank east, outer bank west - cells with
            // sideDot<0 (west) get the cut-bank modulation. Straight reach: cross=0,
            // banks trade roles between reaches as they really do.
            float curvatureCross = geometry.tangentRow()[idx] * geometry.tangentCol()[down]
                    - geometry.tangentCol()[idx] * geometry.tangentRow()[down];

        for (int sample = 0; sample <= samples; sample++) {
            float t = sample / (float) samples;
            float rr = hermite(geometry.row()[idx], geometry.tangentRow()[idx],
                    geometry.row()[down], geometry.tangentRow()[down], t);
            float cc = hermite(geometry.col()[idx], geometry.tangentCol()[idx],
                    geometry.col()[down], geometry.tangentCol()[down], t);
            float flow = lerp(flow0, flow1, t);
            float level = lerp(surface[idx], downstreamSurface, t);
            float sectionRadius = lerp(radius[idx], radius[down], t);
            float sectionBoost = lerp(boost[idx], boost[down], t);
            float sectionDepth = lerp(depth[idx], depth[down], t);
            if (braided != null) {
                // [v40-braided-weave] the sample becomes a woven thread set (weaveChannelSample).
                weaveChannelSample(rr, cc, level, flow, sectionRadius, sectionBoost, sectionDepth, idx, down, t, braided,
                        profile, load, waterSurface, valley, depthBoost, channelRadius, channelDepth, riverSurfaceMin,
                        widthExaggeration, pixelSizeM, height, width, locks,
                        seed, i0, j0, geometry.tangentRow()[idx], geometry.tangentCol()[idx], curvatureCross, banks);
            } else {
                stampChannelPoint(rr, cc, level, flow, sectionRadius, sectionBoost, sectionDepth, widthExaggeration,
                        profile, load, waterSurface, valley, depthBoost, channelRadius, channelDepth, riverSurfaceMin, height, width, locks,
                        seed, i0, j0, geometry.tangentRow()[idx], geometry.tangentCol()[idx], curvatureCross, banks);
            }
        }
    }

    /** [v40-braided-weave 2026-12-24] Weave fields + config threaded to the stamping loop as one
     *  parameter (the BankAsymmetry pattern). The fields are derived per analysis window, not
     *  cache identity; the four config keys ride TileKey instead. [v41] amplitudeWidths becomes
     *  swayFraction (sway as a fraction of the thread pitch) - slot geometry replaces the v40
     *  sine phase slots (their values pile at the belt edges, arcsine-distributed). */
    private record BraidedField(float[] gate, float[] leftPx, float[] rightPx, int threads,
                                float swayFraction, float wavelengthWidths, int minWavelengthPx) {}

    /**
     * [v40-braided-weave 2026-12-24] Pass 1: the valley-bottom budget each side of the meandered
     * centre, in display pixels. The belt is g-weighted - lerp(beltFractionMin, 1, gate) - because
     * the real controls on braid-plain width (sediment supply, flow variability) are missing from
     * the engine and the gate stands in for them: edge-of-domain reaches take a fraction of the
     * floor, deep-braided reaches spread across all of it. The belt caps at the climb-limited
     * valley scan (the same wall the meander law stops at, v29 display-space climb) and is charged
     * the meander offset actually spent (the v32 shared-budget precedent). Gate-zero cells keep a
     * zero budget and skip the scan entirely - the non-braided map pays nothing for this pass.
     */
    private static float[][] braidedBudgets(float[] gate, int[] channelCells, int[] downstream,
            float[] accumulation, boolean[] visible, ReachShape shape, float[] reference,
            float beltFractionMin, int height, int width, float pixelSizeM, float widthExaggeration) {
        int count = channelCells.length;
        int n = height * width;
        // Position chain, the same construction as shapeReaches: along-reach smoothing walks positions.
        int[] positionOf = new int[n];
        Arrays.fill(positionOf, -1);
        for (int position = 0; position < count; position++) positionOf[channelCells[position]] = position;
        int[] downPosition = new int[count];
        int[] upPosition = new int[count];
        Arrays.fill(upPosition, -1);
        for (int position = 0; position < count; position++) {
            int idx = channelCells[position];
            int down = downstream[idx];
            int downPos = down >= 0 && visible[down] ? positionOf[down] : -1;
            downPosition[position] = downPos;
            if (downPos >= 0) {
                int current = upPosition[downPos];
                if (current < 0 || accumulation[idx] > accumulation[channelCells[current]]) {
                    upPosition[downPos] = position;
                }
            }
        }
        float[] rawLeft = new float[count];
        float[] rawRight = new float[count];
        HydrologyParallel.forEachTask(count, position -> {
            int idx = channelCells[position];
            float g = gate[idx];
            if (g <= 0.0f) return; // non-braided cell: zero budget, no scan
            int row = idx / width;
            int col = idx - row * width;
            // Belt demand: the g-weighted fraction of the valley floor, magnified into display
            // space with everything else the K stretch touches (B/W stays K-invariant).
            float beltPx = lerp(beltFractionMin, 1.0f, g) * shape.floorPx()[position] * widthExaggeration;
            if (beltPx <= 0.0f) return;
            // The meander offset this cell already spent is charged to both sides (shared budget).
            float spentRow = shape.offsetRow()[idx];
            float spentCol = shape.offsetCol()[idx];
            float spentPx = (float) Math.sqrt(spentRow * spentRow + spentCol * spentCol);
            // Per-side climb-limited scan on the shapeReaches normal (+perp = the right side).
            float perpRow = -shape.tangentCol()[idx];
            float perpCol = shape.tangentRow()[idx];
            float rise = MEANDER_CLIMB_M * widthExaggeration; // v29: the wall scales with the demand it bounds
            int maxSteps = (int) Math.ceil(beltPx) + 1;
            int left = scanValleySide(reference, row + 0.5f, col + 0.5f, -perpRow, -perpCol,
                    reference[idx], rise, maxSteps, height, width);
            int right = scanValleySide(reference, row + 0.5f, col + 0.5f, perpRow, perpCol,
                    reference[idx], rise, maxSteps, height, width);
            rawLeft[position] = Math.max(0.0f, Math.min(beltPx, left) - spentPx);
            rawRight[position] = Math.max(0.0f, Math.min(beltPx, right) - spentPx);
        });
        // Four rounds of along-reach easing, the meander offset recipe: budgets ramp into
        // neighbours instead of jumping at confinement breaks.
        float[] leftPos = smoothAlongReach(rawLeft, upPosition, downPosition, 4);
        float[] rightPos = smoothAlongReach(rawRight, upPosition, downPosition, 4);
        float[] leftGrid = new float[n];
        float[] rightGrid = new float[n];
        for (int position = 0; position < count; position++) {
            int idx = channelCells[position];
            leftGrid[idx] = Math.max(0.0f, leftPos[position]);
            rightGrid[idx] = Math.max(0.0f, rightPos[position]);
        }
        return new float[][]{leftGrid, rightGrid};
    }

    /**
     * [v40-braided-weave 2026-12-24] Pass 2: one Hermite sample becomes a woven thread set. The
     * thread count is DERIVED, never configured: N = clamp(1 + g*(B/W - 1)/spacing, 1, cap) with
     * B the budget pass' valley-bottom room and W the display width - a wider valley buys more
     * threads, a gorge buys none (B and W both live in display pixels, so K cancels and the
     * magnifier leaves the thread count alone). Side thread k fades in with
     * smoothstep(clamp01(N - k)): shares slide continuously as the valley widens, no integer
     * popping (the fan-case lesson). Every thread stamps as a flow-preserving miniature of the
     * mother section - radius and depth both x share^0.4, so width/depth holds - sharing the
     * mother tangent, level and flow; only the centre moves. The weave phase is one world-keyed
     * value-noise lattice sampled at the moving sample position (the v31 bank-noise pattern,
     * cross-window deterministic), thread k sitting at phase slot k/cap. Displacement is clamped
     * per side to budget - thread radius, so the thread edge rides the valley wall, never
     * through it; a wavelength the grid cannot resolve zeroes the amplitude (small streams
     * degrade to one honest thread). g = 0 exits before any of this on the exact v39 stamp; the
     * multiply-zero identities below are a second line of defence, not the relied-upon path.
     */
    private static void weaveChannelSample(float rr, float cc, float level, float flow,
            float sectionRadius, float sectionBoost, float sectionDepth,
            int idx, int down, float t, BraidedField braided,
            float[] profile, float[] load, float[] waterSurface, float[] valley, float[] depthBoost,
            float[] channelRadius, float[] channelDepth, float[] riverSurfaceMin,
            float widthExaggeration, float pixelSizeM, int height, int width, Object[] locks,
            long seed, int i0, int j0, float tangentRow, float tangentCol,
            float curvatureCross, BankAsymmetry banks) {
        // Gate and budgets interpolate along the segment exactly like the mother section values.
        float g = down >= 0 ? lerp(braided.gate()[idx], braided.gate()[down], t) : braided.gate()[idx];
        if (g <= 0.0f) {
            // Identity escape: no gate, the mother stamp - byte for byte the v39 call.
            stampChannelPoint(rr, cc, level, flow, sectionRadius, sectionBoost, sectionDepth, widthExaggeration,
                    profile, load, waterSurface, valley, depthBoost, channelRadius, channelDepth, riverSurfaceMin, height, width, locks,
                    seed, i0, j0, tangentRow, tangentCol, curvatureCross, banks);
            return;
        }
        float leftPx = down >= 0 ? lerp(braided.leftPx()[idx], braided.leftPx()[down], t) : braided.leftPx()[idx];
        float rightPx = down >= 0 ? lerp(braided.rightPx()[idx], braided.rightPx()[down], t) : braided.rightPx()[idx];
        float displayRadius = sectionRadius * widthExaggeration;
        int fuse = braided.threads();
        // [v41-braid-capacity] The thread count is the SOLUTION of the capacity equation
        // (BRAIDED-DESIGN.md Phase 2.5), not a clamped estimate: demand = W + g*(B - W)
        // (energy-weighted: g -> 0 collapses demand to W, so N -> 1 continuously), and
        // braidLoad(N) = W*[f0^0.4 + sum fk^0.4] + bar*sum fade_k grows strictly with N,
        // so the root is unique and bisected below. braided_threads is a fault fuse only: a
        // valley demanding more than the fuse under-fills at N = fuse (bars run wider than the
        // minimum) - normal terrain never reaches it. (v40: N = clamp(1 + g*(B/W-1)/1.5, 1,
        // cap), an unbounded estimate kept decent by its clamp - the clamp was covering for the
        // formula. max's ruling: limits exist to catch out-of-range faults, never to hold up
        // normal operation.)
        float widthPx = 2.0f * displayRadius;
        float budgetPx = leftPx + rightPx;
        float demandPx = widthPx + g * (budgetPx - widthPx);
        float nThreads = braidDemand(demandPx, widthPx, g, fuse);
        // Weave phase: the world-keyed lattice sampled at the moving sample position, normalized
        // to [0, 1) so one noise period is one weave cycle. Below the resolvability floor the
        // sway is zero - small streams keep straight slot threads (or one honest thread).
        float lambdaPx = braided.wavelengthWidths() * 2.0f * displayRadius;
        float swayFraction = braided.swayFraction();
        boolean swayOn = swayFraction > 0.0f && lambdaPx >= braided.minWavelengthPx();
        float phase = swayOn ? 0.5f * smoothValueNoise(BRAIDED_WEAVE_SEED, i0 + rr, j0 + cc, lambdaPx) + 0.5f : 0.5f;
        // The weave normal: the same perp the budget pass scanned with (+perp = right budget).
        float perpRow = -tangentCol;
        float perpCol = tangentRow;
        float minThreadRadiusPx = MIN_CHANNEL_RADIUS_M / Math.max(1.0f, pixelSizeM);
        int kMax = (int) Math.ceil(nThreads);
        // Pass 1 (one sweep, zero allocation - this runs per stamped sample): per-side share
        // sums over the resolvable threads. An unresolvably thin thread is skipped and its
        // share returns to the main thread (the water stays in the drawn channel) - the same
        // radius floor the stamp pass applies, so both passes agree on the active set.
        float sumShare = 0.0f;
        float scaleRight = 0.0f;
        float scaleLeft = 0.0f;
        float fadeRight = 0.0f;
        float fadeLeft = 0.0f;
        for (int k = 1; k < kMax; k++) {
            float fade = smoothstep(clamp01(nThreads - k));
            if (fade <= 0.0f) break;
            float share = (g / nThreads) * fade;
            float scale = (float) Math.pow(share, BRAIDED_THREAD_SHARE_EXP);
            if (sectionRadius * scale < minThreadRadiusPx) continue;
            sumShare += share;
            if ((k & 1) == 1) { scaleRight += scale; fadeRight += fade; }
            else { scaleLeft += scale; fadeLeft += fade; }
        }
        float mainScale = (float) Math.pow(Math.max(0.0f, 1.0f - sumShare), BRAIDED_THREAD_SHARE_EXP);
        float mainRadiusPx = sectionRadius * mainScale * widthExaggeration;
        // The slot layout spends exactly braidLoad(N) across both sides (2R_k = widthPx*scale_k),
        // so a side fits its budget whenever the budgets split like the threads do. An
        // asymmetric valley squeezes its long side: c = min(1, budget/D), the whole side scales
        // in - wall-side threads merge into bands, the valley-wall squeeze made visible.
        float demandRight = mainRadiusPx + widthPx * scaleRight + BRAIDED_BAR_MIN_PX * fadeRight;
        float demandLeft = mainRadiusPx + widthPx * scaleLeft + BRAIDED_BAR_MIN_PX * fadeLeft;
        float squeezeRight = Math.min(1.0f, rightPx / Math.max(demandRight, EPS));
        float squeezeLeft = Math.min(1.0f, leftPx / Math.max(demandLeft, EPS));
        // Sway: a fraction of the thread pitch, phase-flipped between same-side neighbours -
        // converging threads drown the bar into a deep channel, diverging threads widen it
        // (the braid converge/diverge dynamics emerge, no special case). Clamped to the side
        // budget so a thread never crosses the valley wall.
        float sway = swayOn ? swayFraction : 0.0f;
        // Pass 2: stamp the side threads, slots laid from the centreline outward (odd k right,
        // even k left): slot centre = previous outer edge + bar + R_k.
        float outerRight = mainRadiusPx;
        float outerLeft = mainRadiusPx;
        int sideIndexRight = 0;
        int sideIndexLeft = 0;
        for (int k = 1; k < kMax; k++) {
            float fade = smoothstep(clamp01(nThreads - k));
            if (fade <= 0.0f) break;
            float share = (g / nThreads) * fade;
            float scale = (float) Math.pow(share, BRAIDED_THREAD_SHARE_EXP);
            if (sectionRadius * scale < minThreadRadiusPx) continue;
            float threadRadiusPx = sectionRadius * scale * widthExaggeration;
            boolean right = (k & 1) == 1;
            float squeeze = right ? squeezeRight : squeezeLeft;
            float budget = right ? rightPx : leftPx;
            float slot = (right ? outerRight : outerLeft) + BRAIDED_BAR_MIN_PX + threadRadiusPx;
            if (right) outerRight = slot + threadRadiusPx;
            else outerLeft = slot + threadRadiusPx;
            int sideIndex = right ? sideIndexRight++ : sideIndexLeft++;
            // Sway demand: a fraction of this thread's pitch (2R + bar), never past the budget.
            float threadSway = Math.min(sway * (2.0f * threadRadiusPx + BRAIDED_BAR_MIN_PX),
                    Math.max(0.0f, budget - squeeze * slot - threadRadiusPx));
            float theta = (float) (2.0 * Math.PI * phase + Math.PI * (sideIndex & 1)); // [v41] explicit float cast: Math.PI is double, no implicit narrowing
            float delta = squeeze * slot + threadSway * (float) Math.sin(theta);
            stampChannelPoint(rr + delta * perpRow, cc + delta * perpCol, level, flow,
                    sectionRadius * scale, sectionBoost, sectionDepth * scale, widthExaggeration,
                    profile, load, waterSurface, valley, depthBoost, channelRadius, channelDepth, riverSurfaceMin, height, width, locks,
                    seed, i0, j0, tangentRow, tangentCol, curvatureCross, banks);
        }
        // [v41-sway-guard 2026-12-24, max ruled plan A] Main-thread sway weight smoothstep(N-1),
        // gated by the braid actually existing: the radius floor in the loop above may skip
        // every side thread (low resolution / small mother section - the equation wants
        // N > 1, the stamp pass draws a lone main thread), and a lone main thread swaying
        // beside an absent braid breaks the v39 identity (v39 rivers never sway). The gate
        // reads the active set of the skip test above (sideIndex counters only advance for
        // stamped threads) - one definition of "a braid exists". Sway is thread interaction:
        // no side thread, no interaction, no sway. The g -> 0 identity path zeroes BOTH terms
        // (N = 1 and zero active sides), the constructive identity is unchanged. The block
        // sits after the loop because the active count only exists there; the loop touches
        // none of its inputs, so the normal-path value equals the pre-loop form bit for bit.
        float mainSway = sway * smoothstep(clamp01(nThreads - 1.0f))
                * (sideIndexRight + sideIndexLeft > 0 ? 1.0f : 0.0f)
                * (mainRadiusPx + BRAIDED_BAR_MIN_PX);
        mainSway = Math.min(mainSway, Math.max(0.0f, Math.min(leftPx, rightPx) - mainRadiusPx - BRAIDED_BAR_MIN_PX));
        float mainDelta = mainSway * (float) Math.sin(2.0 * Math.PI * phase);
        // Main thread: slot 0 on the centreline. With every side share skipped pow(1, 0.4) = 1
        // exactly and the sway weight is 0 - this is the mother section at the sample, byte for byte.
        stampChannelPoint(rr + mainDelta * perpRow, cc + mainDelta * perpCol, level, flow,
                sectionRadius * mainScale, sectionBoost, sectionDepth * mainScale, widthExaggeration,
                profile, load, waterSurface, valley, depthBoost, channelRadius, channelDepth, riverSurfaceMin, height, width, locks,
                seed, i0, j0, tangentRow, tangentCol, curvatureCross, banks);
    }

    /**
     * [v41-braid-capacity] Solve the thread count N from the valley capacity: the unique root of
     * braidLoad(N) = demand (braidLoad grows strictly with N). N = 1 when the demand fits the
     * mother width (g -> 0 collapses continuously); N = fuse when even the fuse under-fills
     * (braided_threads as a fault fuse - normal terrain never reaches it). 14 bisection steps
     * resolve N to fuse/2^14, far below what the smoothstep fade-ins can feel.
     */
    private static float braidDemand(float demandPx, float widthPx, float g, int fuse) {
        if (demandPx <= widthPx) return 1.0f;
        if (fuse <= 1 || braidLoad((float) fuse, widthPx, g) <= demandPx) return Math.max(1.0f, (float) fuse);
        float lo = 1.0f;
        float hi = (float) fuse;
        for (int step = 0; step < 14; step++) {
            float mid = 0.5f * (lo + hi);
            if (braidLoad(mid, widthPx, g) <= demandPx) lo = mid;
            else hi = mid;
        }
        return lo;
    }

    /**
     * [v41-braid-capacity] Display px a woven cross-section of n threads occupies: thread
     * widths (2R_k = widthPx * scale_k, flow shares f_k = (g/n)*smoothstep fade) plus one
     * minimum dry bar per fading-in thread - the constraint the v40 count law lacked (threads
     * separated by exposed bars are what makes a braid a braid). Continuous form by design:
     * the stamp-pass radius floor is a resolution guard at write time, not part of the equation.
     */
    private static float braidLoad(float nThreads, float widthPx, float g) {
        float sumScale = 0.0f;
        float sumFade = 0.0f;
        int kMax = (int) Math.ceil(nThreads);
        for (int k = 1; k < kMax; k++) {
            float fade = smoothstep(clamp01(nThreads - k));
            if (fade <= 0.0f) break;
            sumScale += (float) Math.pow((g / nThreads) * fade, BRAIDED_THREAD_SHARE_EXP);
            sumFade += fade;
        }
        float mainScale = (float) Math.pow(Math.max(0.0f, 1.0f - (g / nThreads) * sumFade), BRAIDED_THREAD_SHARE_EXP);
        return widthPx * (mainScale + sumScale) + BRAIDED_BAR_MIN_PX * sumFade;
    }

    /**
     * Reproduce archive 29's constrained centre-line smoothing without its dense point sampling.
     * The two work buffers are reused as tangent storage after the third pass to limit allocation.
     */
    private static CenterlineGeometry smoothCenterlineGeometry(
            long seed, int i0, int j0, float[] surface, int[] downstream,
            float[] accumulation, boolean[] visible, int[] channelCells,
            float[] offsetRow, float[] offsetCol,
            int height, int width, float pixelSizeM) {
        int n = height * width;
        int channelCount = channelCells.length;
        // [v32-tributary-merge] the dominant-upstream map moved to a shared helper so the
        // tributary reshape pass walks the same trunk attribution this smoother builds on.
        int[] dominantUpstream = computeDominantUpstream(downstream, accumulation, visible, channelCells, n);

        float[] rowA = new float[n];
        float[] colA = new float[n];
        float[] rowB = new float[n];
        float[] colB = new float[n];
        HydrologyParallel.forEachTask(channelCount, position -> {
            int idx = channelCells[position];
            int row = idx / width;
            rowA[idx] = Math.max(0.5f, Math.min(height - 0.5f, row + 0.5f + offsetRow[idx]));
            colA[idx] = Math.max(0.5f, Math.min(width - 0.5f, idx - row * width + 0.5f + offsetCol[idx]));
        });

        float[] sourceRow = rowA;
        float[] sourceCol = colA;
        float[] targetRow = rowB;
        float[] targetCol = colB;
        for (int pass = 0; pass < 3; pass++) {
            float[] passSourceRow = sourceRow;
            float[] passSourceCol = sourceCol;
            float[] passTargetRow = targetRow;
            float[] passTargetCol = targetCol;
            HydrologyParallel.forEachTask(channelCount, position -> {
                int idx = channelCells[position];
                float row = passSourceRow[idx];
                float col = passSourceCol[idx];
                int up = dominantUpstream[idx];
                int down = downstream[idx];
                if (up >= 0 && down >= 0 && visible[down]) {
                    row = passSourceRow[idx] * 0.38f
                            + passSourceRow[up] * 0.31f + passSourceRow[down] * 0.31f;
                    col = passSourceCol[idx] * 0.38f
                            + passSourceCol[up] * 0.31f + passSourceCol[down] * 0.31f;
                }
                setClampedCenter(passTargetRow, passTargetCol, idx, row, col, offsetRow, offsetCol, height, width, MAX_CENTERLINE_DISPLACEMENT_PX); // [v34] 3-pass leash unchanged; the spline pass passes its own budget
            });
            float[] swap = sourceRow;
            sourceRow = targetRow;
            targetRow = swap;
            swap = sourceCol;
            sourceCol = targetCol;
            targetCol = swap;
        }


        // After three passes targetRow/targetCol are the unused pair, so reuse them as tangents.
        Arrays.fill(targetRow, 0.0f);
        Arrays.fill(targetCol, 0.0f);
        float[] finalSourceRow = sourceRow;
        float[] finalSourceCol = sourceCol;
        float[] tangentRow = targetRow;
        float[] tangentCol = targetCol;
        HydrologyParallel.forEachTask(channelCount, position -> {
            int idx = channelCells[position];
            int up = dominantUpstream[idx];
            int down = downstream[idx];
            boolean hasUp = up >= 0 && visible[up];
            boolean hasDown = down >= 0 && visible[down];
            if (hasUp && hasDown) {
                tangentRow[idx] = (finalSourceRow[down] - finalSourceRow[up]) * 0.50f;
                tangentCol[idx] = (finalSourceCol[down] - finalSourceCol[up]) * 0.50f;
            } else if (hasDown) {
                tangentRow[idx] = finalSourceRow[down] - finalSourceRow[idx];
                tangentCol[idx] = finalSourceCol[down] - finalSourceCol[idx];
            } else if (hasUp) {
                tangentRow[idx] = finalSourceRow[idx] - finalSourceRow[up];
                tangentCol[idx] = finalSourceCol[idx] - finalSourceCol[up];
            }
            clampVectorLength(tangentRow, tangentCol, idx, 1.35f);
        });
        return new CenterlineGeometry(sourceRow, sourceCol, targetRow, targetCol);
    }
    // [v34-centerline-spline] scratch layout for the local cubic fit: 15 moment
    // accumulators (Hann-weighted sums of 1, u..u^6, u^k*row, u^k*col), then the 4x6
    // augmented normal-equation matrix, then the two u=0 fit coefficients.
    private static final int ACC_SW = 0, ACC_SWU = 1, ACC_SWU2 = 2, ACC_SWU3 = 3,
            ACC_SWU4 = 4, ACC_SWU5 = 5, ACC_SWU6 = 6,
            ACC_SWR = 7, ACC_SWUR = 8, ACC_SWU2R = 9, ACC_SWU3R = 10,
            ACC_SWC = 11, ACC_SWUC = 12, ACC_SWU2C = 13, ACC_SWU3C = 14,
            ACC_MATRIX = 16, ACC_FIT_ROW = 40, ACC_FIT_COL = 41, ACC_TOTAL = 42;
    /**
     * [v34-centerline-spline] Position-layer centreline smoothing - the fan-seam root fix
     * (lab26/30/31/32). The D8 lattice folds the true valley line into ~35 px direction
     * runs; the v30 3-pass kernel rounds the 1-cell zigzag but the run-scale fold passes
     * straight through, and stamping reproduces it as the fan-seam shoreline. This pass
     * refits every position with a Hann-weighted local cubic along the chain: the fold
     * flattens (it is below window-scale curvature) while real bends survive. Confluence
     * cells (in-degree >= 2) are pinned with ANCHOR_PIN_WEIGHT so the fit interpolates
     * them; every write is clamped to MAX_SPLINE_DISPLACEMENT_PX, an order below the
     * meander amplitudes it must preserve. Window walks read the shadow copy only and
     * stay inside the analysis halo (stepCap), so two tiles sharing a cell compute
     * identical fits - no cross-tile seams. Setting river.centerline_spline_cutoff_widths
     * to 0 disables the pass (bit-equal v33); degenerate windows soft-fail to the
     * unsmoothed position.
     */
    private static void smoothCenterlineSpline(CenterlineGeometry geometry, int[] downstream,
            float[] accumulation, boolean[] visible, int[] channelCells,
            float[] offsetRow, float[] offsetCol, float[] radius, float widthExaggeration,
            int height, int width, int n) {
        // [v34] 0 disables the pass entirely (bit-equal v33 stamping).
        float cutoff = TerrainDiffusionConfig.riverCenterlineSplineCutoffWidths();
        if (cutoff <= 0.0f) return;
        // Halo budget, the v33 contract: the longest chain walk costs a diagonal step
        // (sqrt(2) cells), so the half-window is capped in chain steps and every full
        // window stays inside the analysis halo - graceful degradation, never an
        // out-of-halo read.
        int halo = TerrainDiffusionConfig.hydrologyAnalysisHalo();
        int stepCap = (int) Math.floor((halo - 1) / Math.sqrt(2.0));
        if (stepCap < 2) return; // degenerate halo: no window to fit over
        int[] dominantUpstream = computeDominantUpstream(downstream, accumulation, visible, channelCells, n);
        boolean[] onChannel = new boolean[n];
        for (int idx : channelCells) onChannel[idx] = true;
        // Confluence anchors: in-degree >= 2 (two or more visible channel cells point at
        // the same downstream), counted once over the downstream pointers, O(channelCells).
        int[] indegree = new int[n];
        for (int idx : channelCells) {
            int down = downstream[idx];
            if (down >= 0 && visible[down] && onChannel[down]) indegree[down]++;
        }
        // Hann kernel, shared shape with the v33 tangent smoother: w(u) = 0.5(1+cos(pi u))
        // sampled at 1025 points, C1-zero at the window edge, scale-invariant.
        float[] hann = new float[1025];
        for (int j = 0; j <= 1024; j++) {
            hann[j] = 0.5f * (1.0f + (float) Math.cos(Math.PI * j / 1024.0));
        }
        // Jacobi shadow copies, the v33 discipline: fits read pre-pass positions, writes
        // go to the geometry arrays - order-independent and halo-deterministic.
        float[] oldRow = new float[n];
        float[] oldCol = new float[n];
        for (int idx : channelCells) {
            oldRow[idx] = geometry.row()[idx];
            oldCol[idx] = geometry.col()[idx];
        }
        // [v34] per-cell fit windows start below.
        // Per-thread workspace (layout constants above). ThreadLocal so the per-cell
        // hot loop allocates nothing - the memory-churn guard.
        ThreadLocal<double[]> scratchLocal = ThreadLocal.withInitial(() -> new double[ACC_TOTAL]);
        int channelCount = channelCells.length;
        HydrologyParallel.forEachTask(channelCount, position -> {
            int idx = channelCells[position];
            if (indegree[idx] >= 2) return; // confluence anchor: measured truth stays put
            // Half-window in chain steps, the v33 scale: c x display footprint radius
            // (radius is in grid cells; footprint = radius x K in cells), capped by halo.
            float displayRadius = radius[idx] * widthExaggeration;
            int half = (int) Math.floor(cutoff * displayRadius);
            if (half > stepCap) half = stepCap;
            if (half < 2) return; // too few samples for a cubic: keep the v33 position
            double[] scratch = scratchLocal.get();
            if (fitWindowCubic(scratch, idx, hann, half, downstream, dominantUpstream,
                    onChannel, indegree, oldRow, oldCol)) {
                // u = 0 coefficient of the fitted cubic, clamped to the spline budget.
                setClampedCenter(geometry.row(), geometry.col(), idx,
                        (float) scratch[ACC_FIT_ROW], (float) scratch[ACC_FIT_COL],
                        offsetRow, offsetCol, height, width, MAX_SPLINE_DISPLACEMENT_PX);
            }
        });
        // [v34] tangents are re-derived below from the smoothed positions.
        // Positions changed, so tangents must follow: re-derive them from the smoothed
        // positions with the 3-pass scheme (central difference where both neighbours are
        // visible, one-sided at chain ends), then re-apply the arc-length clamp. The
        // forEachTask barrier guarantees the reads see the fully written positions.
        HydrologyParallel.forEachTask(channelCount, position -> {
            int idx = channelCells[position];
            int up = dominantUpstream[idx];
            int down = downstream[idx];
            boolean hasUp = up >= 0 && visible[up];
            boolean hasDown = down >= 0 && visible[down];
            if (hasUp && hasDown) {
                geometry.tangentRow()[idx] = (geometry.row()[down] - geometry.row()[up]) * 0.50f;
                geometry.tangentCol()[idx] = (geometry.col()[down] - geometry.col()[up]) * 0.50f;
            } else if (hasDown) {
                geometry.tangentRow()[idx] = geometry.row()[down] - geometry.row()[idx];
                geometry.tangentCol()[idx] = geometry.col()[down] - geometry.col()[idx];
            } else if (hasUp) {
                geometry.tangentRow()[idx] = geometry.row()[idx] - geometry.row()[up];
                geometry.tangentCol()[idx] = geometry.col()[idx] - geometry.col()[up];
            }
            clampVectorLength(geometry.tangentRow(), geometry.tangentCol(), idx, 1.35f);
        });
    }

    /**
     * [v34] Accumulates the Hann-weighted cubic window for cell idx; the solve lives in
     * solveSymmetric4. The walk mirrors the v33 tangent windows exactly - downstream arm
     * at positive u, dominant-upstream arm at negative u, same onChannel guards, same
     * truncation at network edges - so both smoothers share one notion of the chain
     * through idx. A confluence met inside either arm is measured truth: it takes
     * ANCHOR_PIN_WEIGHT instead of the Hann weight, so the fit interpolates junctions
     * instead of averaging them away. Returns false on degenerate windows (fewer than
     * 4 samples, or a singular normal matrix); the caller then keeps the v33 position.
     * On true, the u = 0 coefficients sit in ACC_FIT_ROW / ACC_FIT_COL.
     */
    private static boolean fitWindowCubic(double[] scratch, int idx, float[] hann, int half,
            int[] downstream, int[] dominantUpstream, boolean[] onChannel,
            int[] indegree, float[] oldRow, float[] oldCol) {
        // Zero the 15 moment accumulators; the solver rebuilds the matrix block.
        Arrays.fill(scratch, 0, ACC_MATRIX, 0.0);
        // Centre sample: u = 0, full Hann weight (hann[0] = 1).
        accumulateWindowCell(scratch, 0.0, hann[0], oldRow[idx], oldCol[idx]);
        int points = 1;
        // Downstream arm: u = step / half in (0, 1]; a confluence met on the arm is
        // pinned exactly like on the upstream arm below - measured truth stays put.
        int c = idx;
        for (int step = 1; step <= half; step++) {
            int dn = downstream[c];
            if (dn < 0 || !onChannel[dn]) break;
            c = dn;
            double w = indegree[c] >= 2 ? ANCHOR_PIN_WEIGHT
                    : hann[(int) (1024.0f * step / half + 0.5f)];
            accumulateWindowCell(scratch, (double) step / half, w, oldRow[c], oldCol[c]);
            points++;
        }
        // Upstream arm along the dominant trunk: u = -step / half, mirrored guards.
        c = idx;
        for (int step = 1; step <= half; step++) {
            int up = dominantUpstream[c];
            if (up < 0 || !onChannel[up]) break;
            c = up;
            // Anchor met on the arm: pin it instead of Hann-weighting it.
            double w = indegree[c] >= 2 ? ANCHOR_PIN_WEIGHT
                    : hann[(int) (1024.0f * step / half + 0.5f)];
            accumulateWindowCell(scratch, -(double) step / half, w, oldRow[c], oldCol[c]);
            points++;
        }
        // A cubic needs four coefficients; a shorter window adds no information.
        if (points < 4) return false;
        return solveSymmetric4(scratch);
    }

    /**
     * [v34] One sample into the moment accumulators. The Gram matrix needs the
     * Hann-weighted powers of u from degree 0 to 6; the right-hand sides need
     * degrees 0 to 3 weighted by row and by col. The degree-3 moments are not
     * optional: full Gauss-Jordan elimination mixes the highest order into
     * every coefficient, including the value the fit is taken at, u = 0.
     */
    private static void accumulateWindowCell(double[] scratch, double u, double w,
            float r, float c) {
        double wu = w * u;
        double u2 = u * u;
        double u3 = u2 * u;
        double u4 = u2 * u2;
        double u5 = u4 * u;
        double u6 = u3 * u3;
        scratch[ACC_SW] += w;
        scratch[ACC_SWU] += wu;
        scratch[ACC_SWU2] += wu * u;
        scratch[ACC_SWU3] += wu * u2;
        scratch[ACC_SWU4] += wu * u3;
        scratch[ACC_SWU5] += wu * u4;
        scratch[ACC_SWU6] += wu * u5;
        scratch[ACC_SWR] += w * r;
        scratch[ACC_SWUR] += wu * r;
        scratch[ACC_SWU2R] += wu * u * r;
        scratch[ACC_SWU3R] += wu * u2 * r;
        scratch[ACC_SWC] += w * c;
        scratch[ACC_SWUC] += wu * c;
        scratch[ACC_SWU2C] += wu * u * c;
        scratch[ACC_SWU3C] += wu * u2 * c;
    }

    /**
     * [v34] Assembles the 4x6 augmented normal-equation block from the moment
     * accumulators and solves it with full Gauss-Jordan elimination (partial
     * pivoting, both right-hand sides riding along in the same rows). A
     * near-singular window (pivot magnitude below 1e-12) returns false and the
     * caller keeps the v33 position. On success the block is fully reduced, so
     * row 0 carries the constant coefficients - the cubic values at u = 0.
     */
    private static boolean solveSymmetric4(double[] scratch) {
        // Row k: [ Sw u^(k+j) for j = 0..3 | Sw u^k * row | Sw u^k * col ].
        for (int k = 0; k < 4; k++) {
            int base = ACC_MATRIX + k * 6;
            for (int j = 0; j < 4; j++) {
                scratch[base + j] = scratch[ACC_SW + k + j];
            }
            scratch[base + 4] = scratch[ACC_SWR + k];
            scratch[base + 5] = scratch[ACC_SWC + k];
        }
        // [v34] Partial-pivot elimination follows.
        for (int col = 0; col < 4; col++) {
            // Partial pivot: the largest remaining entry in this column.
            int pivot = col;
            double best = Math.abs(scratch[ACC_MATRIX + col * 6 + col]);
            for (int row = col + 1; row < 4; row++) {
                double mag = Math.abs(scratch[ACC_MATRIX + row * 6 + col]);
                if (mag > best) { best = mag; pivot = row; }
            }
            if (best < 1e-12) return false; // near-singular window
            if (pivot != col) { // swap whole augmented rows
                for (int j = 0; j < 6; j++) {
                    int a = ACC_MATRIX + col * 6 + j;
                    int b = ACC_MATRIX + pivot * 6 + j;
                    double t = scratch[a]; scratch[a] = scratch[b]; scratch[b] = t;
                }
            }
            // Scale row col to unit pivot then wipe the column from other rows.
            double pv = scratch[ACC_MATRIX + col * 6 + col];
            for (int j = 0; j < 6; j++) scratch[ACC_MATRIX + col * 6 + j] /= pv;
            for (int q = 0; q < 4; q++) {
                if (q == col) continue;
                double f = scratch[ACC_MATRIX + q * 6 + col];
                if (f == 0.0) continue;
                for (int j = 0; j < 6; j++) {
                    scratch[ACC_MATRIX + q * 6 + j] -= f * scratch[ACC_MATRIX + col * 6 + j];
                }
            }
        }
        // Fully reduced: row 0 holds the constant coefficients at u = 0.
        scratch[ACC_FIT_ROW] = scratch[ACC_MATRIX + 4];
        scratch[ACC_FIT_COL] = scratch[ACC_MATRIX + 5];
        return true;
    }

    /**
     * [v32-tributary-merge] Shared dominant-upstream map: the largest contributing upstream
     * channel cell of every channel cell. The centre-line smoother, the tributary
     * reshape pass and the tangent smoother walk trunk chains through it.
     */
    private static int[] computeDominantUpstream(int[] downstream, float[] accumulation,
                                                  boolean[] visible, int[] channelCells, int n) {
        int[] dominantUpstream = new int[n];
        Arrays.fill(dominantUpstream, -1);
        for (int position = 0; position < channelCells.length; position++) {
            int idx = channelCells[position];
            int down = downstream[idx];
            if (down < 0 || !visible[down]) continue;
            int current = dominantUpstream[down];
            if (current < 0 || accumulation[idx] > accumulation[current]) {
                dominantUpstream[down] = idx;
            }
        }
        return dominantUpstream;
    }


    /**
     * [v32-tributary-merge] C2 - display-layer confluence reshape (lab18 v4/v5).
     *
     * <p>A tributary that runs parallel to its host river inside a one-band offset and then
     * dives in over a handful of cells stamps a near-vertical seam into the union shoreline
     * (the FUSED class of the fan-seam census). This pass re-shapes only that tributary's
     * display centreline - the geometry arrays - onto a Hermite curve that leaves the
     * corridor early (at the configured angle) and enters the host tangent-first, matching
     * the oblique confluences that already read as normal rivers. Flow, accumulation, water
     * levels and depth are untouched; the host's own cells are never moved.</p>
     *
     * <p>Detection is meander-proof (lab18 v5): per upstream chain cell the distance to the
     * host window is median-filtered (window 7); the plateau distance {@code delta0} is the
     * median of {@code d[15..min(K,60)]}; the first crossing back up to
     * {@code 0.85 * delta0} is the dive start {@code sStar}. {@code sStar <= 10} is a sharp
     * dive (reshape); anything farther is an oblique approach and is skipped untouched.
     * Corridor dips always sit after the first crossing, so meander wobble cannot move
     * {@code sStar}.</p>
     *
     * <p>Hosts are processed largest accumulation first, so a tributary joining an already
     * reshaped tributary reads its new position (nested confluences stay consistent).</p>
     */
    private static void reshapeTributaryApproach(
            CenterlineGeometry geometry, int[] downstream, float[] accumulation,
            boolean[] visible, float[] lake, int[] channelCells, int height, int width) {
        // [v32-tributary-merge] 0 disables the pass entirely (bit-equal v31 stamping).
        float angleDeg = TerrainDiffusionConfig.riverTributaryMergeAngleDeg();
        if (angleDeg <= 0.0f) return;
        int n = height * width;
        int[] dominantUpstream = computeDominantUpstream(downstream, accumulation, visible, channelCells, n);
        boolean[] onChannel = new boolean[n];
        for (int idx : channelCells) onChannel[idx] = true;

        // Collect confluence heads, hosts largest-first below.
        int conflCount = 0;
        for (int idx : channelCells) {
            if (isConfluenceTributary(idx, downstream, visible, lake, onChannel, dominantUpstream)) conflCount++;
        }
        if (conflCount == 0) return;
        Integer[] confls = new Integer[conflCount];
        int fill = 0;
        for (int idx : channelCells) {
            if (isConfluenceTributary(idx, downstream, visible, lake, onChannel, dominantUpstream)) {
                confls[fill++] = idx;
            }
        }
        Arrays.sort(confls, (a, b) ->
                Float.compare(accumulation[downstream[b]], accumulation[downstream[a]]));

        for (int idx : confls) {
            reshapeOneConfluence(idx, geometry, downstream, dominantUpstream, onChannel,
                    angleDeg, height, width);
        }
    }

    /**
     * True when idx drains into a live channel head m that is neither a lake cell nor idx's
     * own trunk continuation. Invisible heads are excluded: their geometry is never stamped.
     */
    private static boolean isConfluenceTributary(int idx, int[] downstream, boolean[] visible,
                                                 float[] lake, boolean[] onChannel, int[] dominantUpstream) {
        if (!visible[idx]) return false;
        int m = downstream[idx];
        if (m < 0 || !visible[m] || !onChannel[m]) return false;
        if (lake[m] > 0.0f) return false; // lake outlets: lake geometry is not channel stamping
        return dominantUpstream[m] != idx; // idx is m's trunk continuation - never reshape the trunk
    }

    private static void reshapeOneConfluence(int idx, CenterlineGeometry geometry, int[] downstream,
                                             int[] dominantUpstream, boolean[] onChannel,
                                             float angleDeg, int height, int width) {
        final int maxK = 160;              // upstream chain cap
        final int winUp = 80, winDown = 40; // host window covers d[15..60] at full chain length
        int m = downstream[idx];

        // Tributary chain: cells[0] = m (distance anchor only, NEVER written), cells[1] = idx,
        // cells[k >= 2] = the dominant-upstream spine of the tributary.
        int[] cells = new int[maxK + 1];
        cells[0] = m;
        cells[1] = idx;
        int K = 1;
        int cur = idx;
        while (K < maxK) {
            int up = dominantUpstream[cur];
            if (up < 0 || !onChannel[up]) break;
            cells[++K] = up;
            cur = up;
        }
        if (K < 30) return; // chain too short to measure a plateau

        // Host window: walk m's dominant spine upstream, then follow downstream through m.
        float[] mwRow = new float[winUp + winDown + 1];
        float[] mwCol = new float[winUp + winDown + 1];
        int win = 0;
        int c = m;
        for (int step = 0; step < winUp; step++) {
            int up = dominantUpstream[c];
            if (up < 0 || !onChannel[up]) break;
            c = up;
        }
        while (win <= winUp + winDown) {
            mwRow[win] = geometry.row()[c];
            mwCol[win] = geometry.col()[c];
            win++;
            int dn = downstream[c];
            if (dn < 0 || !onChannel[dn]) break;
            c = dn;
        }
        if (win < 8) return; // degenerate host window near a source/headwater

        // d[k]: distance from each chain cell to the host window (display coordinates).
        float[] d = new float[K + 1];
        for (int k = 0; k <= K; k++) {
            float best = Float.MAX_VALUE;
            float pr = geometry.row()[cells[k]];
            float pc = geometry.col()[cells[k]];
            for (int w = 0; w < win; w++) {
                float dr = pr - mwRow[w];
                float dc = pc - mwCol[w];
                float q = dr * dr + dc * dc;
                if (q < best) best = q;
            }
            d[k] = (float) Math.sqrt(best);
        }
        // Median filter (window 7): kills meander wobble in d without shifting the plateau.
        float[] ds = new float[K + 1];
        float[] scratch = new float[7];
        for (int k = 0; k <= K; k++) {
            int lo = Math.max(0, k - 3);
            int hi = Math.min(K, k + 3);
            int cnt = 0;
            for (int j = lo; j <= hi; j++) scratch[cnt++] = d[j];
            Arrays.sort(scratch, 0, cnt);
            ds[k] = scratch[cnt / 2];
        }
        // Plateau distance delta0: median of d[15..min(K,60)].
        float delta0 = medianOfRange(ds, 15, Math.min(K, 60));
        if (!(delta0 > 0.5f)) return; // no measurable corridor
        // First crossing back up to 0.85*delta0 = the dive start sStar.
        int sStar = -1;
        for (int k = 0; k <= K; k++) {
            if (ds[k] >= 0.85f * delta0) { sStar = k; break; }
        }
        if (sStar < 0 || sStar > 10) return; // oblique approach (x3725 class): leave untouched
        // Plateau sanity: the corridor must really hold past the crossing.
        if (medianOfRange(ds, Math.min(K, sStar + 6), Math.min(K, sStar + 18)) < 0.8f * delta0) return;

        // Reshape window A: leave the corridor this far upstream of the dive start.
        float tanTheta = (float) Math.tan(Math.toRadians(angleDeg));
        int iA = Math.round(sStar + delta0 / tanTheta);
        iA = Math.min(iA, K);
        if (iA <= sStar + 2) iA = Math.min(K, sStar + 3);
        if (iA < 3) return;

        // Hermite replay: p0 = A (keeps its position), p1 = B (the host cell m, never moved);
        // tangents are the *existing* unit tangents times the chord length - the hermite
        // helper takes position-space tangents, and reusing the stored ones avoids the
        // hand-differenced reversal the synthetic lab hit (lab18 v5 lesson). Both stored
        // tangents follow the pipeline convention (down - up = flow direction), so the
        // curve leaves A downstream-first and arrives at B in the host's flow direction.
        float ax = geometry.row()[cells[iA]];
        float ay = geometry.col()[cells[iA]];
        float tax = geometry.tangentRow()[cells[iA]];
        float tay = geometry.tangentCol()[cells[iA]];
        float bx = geometry.row()[m];
        float by = geometry.col()[m];
        float tbx = geometry.tangentRow()[m];
        float tby = geometry.tangentCol()[m];
        float chord = hypotFloat(bx - ax, by - ay);
        if (chord < 1e-4f) return;
        float m0r = tax * chord, m0c = tay * chord;
        float m1r = tbx * chord, m1c = tby * chord;

        // Replay cells 1..iA on the curve; s=1 at the host end. cell[0] (the host cell m)
        // is a virtual endpoint for tangent differencing only - the host is not ours to move.
        float[] newRow = new float[iA + 2];
        float[] newCol = new float[iA + 2];
        newRow[0] = bx;
        newCol[0] = by;
        for (int i = 1; i <= iA; i++) {
            float s = (float) (iA - i) / (float) iA;
            newRow[i] = Math.max(0.5f, Math.min(height - 0.5f, hermite(ax, m0r, bx, m1r, s)));
            newCol[i] = Math.max(0.5f, Math.min(width - 0.5f, hermite(ay, m0c, by, m1c, s)));
        }
        // The upstream neighbour keeps its position; include it so the end tangent is centred.
        if (iA < K) {
            newRow[iA + 1] = geometry.row()[cells[iA + 1]];
            newCol[iA + 1] = geometry.col()[cells[iA + 1]];
        } else {
            newRow[iA + 1] = 2.0f * newRow[iA] - newRow[iA - 1]; // linear extrapolation at the chain head
            newCol[iA + 1] = 2.0f * newCol[iA] - newCol[iA - 1];
        }
        for (int i = 1; i <= iA; i++) {
            geometry.row()[cells[i]] = newRow[i];
            geometry.col()[cells[i]] = newCol[i];
            // Tangent: centred difference on the replayed curve in the smoother's
            // convention (down - up = flow direction). i-1 is the downstream side here,
            // because chain index grows upstream. A reversed sign would hook the
            // consumer hermites and flip bank asymmetry (r2 fix; family bug #2).
            geometry.tangentRow()[cells[i]] = (newRow[i - 1] - newRow[i + 1]) * 0.5f;
            geometry.tangentCol()[cells[i]] = (newCol[i - 1] - newCol[i + 1]) * 0.5f;
            clampVectorLength(geometry.tangentRow(), geometry.tangentCol(), cells[i], 1.35f);
        }
    }

    /** Median of ds[lo..hi] (inclusive); the caller guarantees hi >= lo. */
    private static float medianOfRange(float[] ds, int lo, int hi) {
        int cnt = hi - lo + 1;
        if (cnt <= 0) return 0.0f;
        float[] copy = Arrays.copyOfRange(ds, lo, hi + 1);
        Arrays.sort(copy);
        return copy[cnt / 2];
    }

    /** Keeps a centre within {@code maxDisplacementPx} of its meandered origin: the 3-pass kernel
     * leashes at MAX_CENTERLINE_DISPLACEMENT_PX, the v34 spline pass at MAX_SPLINE_DISPLACEMENT_PX. */
    private static void setClampedCenter(float[] rows, float[] cols, int idx,
                                         float row, float col, float[] offsetRow, float[] offsetCol,
                                         int height, int width, float maxDisplacementPx) {
        int originRowIndex = idx / width;
        float originRow = originRowIndex + 0.5f + offsetRow[idx];
        float originCol = idx - originRowIndex * width + 0.5f + offsetCol[idx];
        float dr = row - originRow;
        float dc = col - originCol;
        float inverseLength = invLength(dr, dc);
        if (inverseLength > 0.0f && 1.0f / inverseLength > maxDisplacementPx) {
            float scale = maxDisplacementPx * inverseLength;
            row = originRow + dr * scale;
            col = originCol + dc * scale;
        }
        rows[idx] = Math.max(0.5f, Math.min(height - 0.5f, row));
        cols[idx] = Math.max(0.5f, Math.min(width - 0.5f, col));
    }

    private static void clampVectorLength(float[] rows, float[] cols, int idx, float maximumLength) {
        float inverseLength = invLength(rows[idx], cols[idx]);
        if (inverseLength <= 0.0f || 1.0f / inverseLength <= maximumLength) return;
        float scale = maximumLength * inverseLength;
        rows[idx] *= scale;
        cols[idx] *= scale;
    }

    /** [v31] Bank-asymmetry parameters for one stamping pass, hoisted once per window. */
    private record BankAsymmetry(float outerFraction, float outerLambdaWidths,
                                 float innerFraction, float innerLambdaWidths, int minWavelengthPx) {}

    private static void stampChannelPoint(float centerR, float centerC, float surface, float flow,
                                          float radius, float boost, float depth, float widthExaggeration, float[] profile, float[] load,
                                          float[] waterSurface, float[] valley, float[] depthBoost,
                                          float[] channelRadius, float[] channelDepth, float[] riverSurfaceMin, int height, int width, Object[] locks,
                                          long seed, int i0, int j0, float tangentRow, float tangentCol,
                                          float curvatureCross, BankAsymmetry banks) {
        // [v22-display-k 2026-12-09] K widens only the stamped footprint (wet disk + valley influence band);
        // the channelRadius/channelDepth merges below keep physical values, so the depth law and the
        // water-level solver never see K (fixes the v21 depth-times-K leak).
        float displayRadius = radius * widthExaggeration;
        // [v31-three-freedom] two-bank asymmetry, display-only: the cut (outer) bank and
        // the point-bar (inner) bank each carry an independent radius modulation sampled
        // at this disk world position, so the modulation walks smoothly along the 0.2 px
        // Hermite samples. channelRadius/channelDepth merges below keep the physical law
        // untouched. The cut bank cuts in on a short wavelength (~2.5 W); the point-bar
        // side slopes gently on a long one (~6 W).
        long bankSeed = seed ^ 0x51D3D35EL;
        float outerLambdaPx = banks.outerLambdaWidths() * 2.0f * displayRadius;
        float innerLambdaPx = banks.innerLambdaWidths() * 2.0f * displayRadius;
        float outerMod = banks.outerFraction() > 0.0f && outerLambdaPx >= banks.minWavelengthPx()
                ? banks.outerFraction() * smoothValueNoise(bankSeed ^ 0x9E3779B9L, i0 + centerR, j0 + centerC, outerLambdaPx)
                : 0.0f;
        float innerMod = banks.innerFraction() > 0.0f && innerLambdaPx >= banks.minWavelengthPx()
                ? banks.innerFraction() * smoothValueNoise(bankSeed ^ 0x85EBCA6BL, i0 + centerR, j0 + centerC, innerLambdaPx)
                : 0.0f;
        // [v31] the bank modulation can widen a disk, so the scan box takes the worst-case
        // (outer) radius; each cell below uses its own side effective radius instead.
        float maxBankMod = Math.max(outerMod, innerMod);
        float scanRadius = displayRadius * (1.0f + Math.max(0.0f, maxBankMod)) * VALLEY_INFLUENCE_RADII;
        int minR = Math.max(0, (int) Math.floor(centerR - scanRadius - 0.75f));
        int maxR = Math.min(height - 1, (int) Math.ceil(centerR + scanRadius + 0.75f));
        int minC = Math.max(0, (int) Math.floor(centerC - scanRadius - 0.75f));
        int maxC = Math.min(width - 1, (int) Math.ceil(centerC + scanRadius + 0.75f));
        float normalizedLoad = normalizedLoad(flow);
        for (int r = minR; r <= maxR; r++) {
            for (int c = minC; c <= maxC; c++) {
                float deltaY = (r + 0.5f) - centerR;
                float deltaX = (c + 0.5f) - centerC;
                // [v31] which bank feeds this cell: sideDot projects the cell offset on the
                // left normal n = (tR, -tC) - the same perp shapeReaches uses; curvatureCross
                // (passed in) is dt.n, so its sign says which side holds the centre of
                // curvature (the inner bank). The outer/cut bank is the side AWAY from the
                // centre: outer <=> sideDot * curvatureCross < 0. Worked example: flow south
                // (tR=1, tC=0) bending east (left turn, cross=+1): centre on the east side,
                // inner bank east, outer bank west; west cells (sideDot<0) get the cut
                // modulation. A straight reach keeps cross=0 and both banks take the gentle
                // point-bar modulation.
                float sideDot = deltaX * tangentRow - deltaY * tangentCol;
                boolean outerSide = sideDot * curvatureCross < 0.0f;
                float bankMod = outerSide ? outerMod : innerMod;
                float effectiveRadius = displayRadius * (1.0f + bankMod);
                float effectiveValleyRadius = effectiveRadius * VALLEY_INFLUENCE_RADII;
                float distance = hypotFloat(deltaY, deltaX);
                if (distance > effectiveValleyRadius + 0.50f) continue;
                int target = r * width + c;
                float valleyValue = smoothstep(clamp01(1.0f - distance / Math.max(0.55f, effectiveValleyRadius + 0.35f)));
                float section = 0.0f;
                if (distance <= effectiveRadius + 0.50f) {
                    float x = clamp01(1.0f - distance / Math.max(0.55f, effectiveRadius + 0.35f));
                    section = x > 0.0f ? smoothstep(x) : 0.0f;
                }
                // profile/load/valley only ever increase during stamping, so when this sample can
                // neither raise any nor tie the section (exact ties still update via a
                // lower surface), the update is a guaranteed no-op. The unlocked reads are
                // safe for the same monotonicity reason: a stale (smaller) value can only
                // cause a redundant locked call, never a wrong skip.
                // [v42-determinism 2026-12-24] that no-op proof covers only the monotone trio,
                // but updateChannelCell has since grown four more writes that do NOT follow the
                // section winner: waterSurface (independent running max, v30), riverSurfaceMin
                // (independent running min, v37) and the channelRadius/channelDepth max-merges.
                // A weak-section sample carrying a lower or higher surface can still contribute
                // and must not be skipped: the lost surface was the workers>1 checksum drift
                // (and a deterministic loss even at workers=1). The radius/depth shield cannot
                // ride on load monotonicity either - normalizedLoad saturates at 1.0 above
                // 18x MIN_VISIBLE_FLOW while the radius keeps growing downstream. Each extra
                // conjunct matches exactly one write; every field read here is monotone
                // (max-merge fields only rise, the min field only falls), so a stale value can
                // still only produce a redundant locked call, never a wrong skip. A NaN surface
                // writes nothing to either surface field, so its conjunct is short-circuited; a
                // NaN target field compares false and forces the locked first write.
                boolean channelNoop = section <= 0.0f
                        || (section < profile[target] && normalizedLoad <= load[target]
                        && radius <= channelRadius[target] && depth <= channelDepth[target]
                        && (!Float.isFinite(surface)
                        || (surface <= waterSurface[target] && surface >= riverSurfaceMin[target])));
                if (channelNoop && valleyValue <= valley[target]) continue;
                if (locks == null) {
                    updateChannelCell(target, section, normalizedLoad, surface, boost, radius, depth, valleyValue,
                            profile, load, waterSurface, valley, depthBoost, channelRadius, channelDepth, riverSurfaceMin);
                } else {
                    synchronized (locks[target & (locks.length - 1)]) {
                        updateChannelCell(target, section, normalizedLoad, surface, boost, radius, depth, valleyValue,
                                profile, load, waterSurface, valley, depthBoost, channelRadius, channelDepth, riverSurfaceMin);
                    }
                }
            }
        }
    }

    /** 8-neighbour row offsets for the water-surface low-pass. */
    private static final int[] WET_PASS_DR = {-1, -1, -1, 0, 0, 1, 1, 1};
    /** 8-neighbour column offsets for the water-surface low-pass. */
    private static final int[] WET_PASS_DC = {-1, 0, 1, -1, 1, -1, 0, 1};

    /**
     * [v30-level-merge] One 3x3 low-pass over the stamped water surface: each wet cell keeps
     * half its own level and takes half the mean of its finite wet neighbours, so overlapping
     * stamps' levels ramp into each other instead of meeting in a one-metre wall. Reads from a
     * snapshot, so rows stay independent under HydrologyParallel (deterministic).
     */
    private static void smoothWaterSurface(float[] profile, float[] waterSurface, int height, int width) {
        float[] source = waterSurface.clone();
        HydrologyParallel.forEachRow(1, height - 1, width, r -> {
            for (int c = 1; c < width - 1; c++) {
                int idx = r * width + c;
                if (profile[idx] <= 0.0f || !Float.isFinite(source[idx])) continue;
                float sum = 0.0f;
                int count = 0;
                for (int k = 0; k < 8; k++) {
                    float neighbour = source[(r + WET_PASS_DR[k]) * width + c + WET_PASS_DC[k]];
                    if (Float.isFinite(neighbour)) {
                        sum += neighbour;
                        count++;
                    }
                }
                if (count == 0) continue;
                waterSurface[idx] = 0.5f * source[idx] + 0.5f * (sum / count);
            }
        });
    }

    /**
     * [v37-pond-breach 2026-12-22] Drain ponds a river has breached. During stamping every wet-disk
     * cell records the lowest river surface offered to it ({@code riverSurfaceMin}); a pond body
     * whose fill surface sits more than {@code thresholdM} above the lowest such level anywhere on
     * its cells hangs above the river that carved past its rim, so the pond breaches and drains to
     * that spill level: stamped cells become river (lake cleared, surface = spill), unstamped cells
     * keep a residual pool where the ground lies below the spill level and dry out above it.
     * Through-flow ponds are exempt by construction - the river surface on their cells equals the
     * pond surface, so the difference is zero and they never breach. A threshold of 0 disables the pass.
     */
    private static void breachHighPonds(WaterBodies bodies, float[] lake, float[] waterSurface,
                                        float[] riverSurfaceMin, float[] elevation, float[] filledSurface,
                                        float thresholdM, int n) {
        if (thresholdM <= 0.0f || bodies == null) return;
        int bodyCount = bodies.maxDepth.length;
        float[] spill = new float[bodyCount];
        float[] pondSurface = new float[bodyCount];
        Arrays.fill(spill, Float.NaN);
        Arrays.fill(pondSurface, Float.NaN);
        // Serial reduction: the per-body minima must be complete before any breach decision, and the
        // lake cells are a small fraction of the grid, so one deterministic pass beats a lock per body.
        for (int idx = 0; idx < n; idx++) {
            if (lake[idx] <= 0.0f) continue;
            int body = bodies.bodyOf[idx];
            if (body < 0) continue;
            float river = riverSurfaceMin[idx];
            if (Float.isFinite(river) && (!Float.isFinite(spill[body]) || river < spill[body])) {
                spill[body] = river;
            }
            if (!Float.isFinite(pondSurface[body])) pondSurface[body] = filledSurface[idx];
        }
        boolean[] breach = new boolean[bodyCount];
        for (int body = 0; body < bodyCount; body++) {
            if (Float.isFinite(spill[body]) && Float.isFinite(pondSurface[body])
                    && pondSurface[body] - spill[body] > thresholdM) {
                breach[body] = true;
            }
        }
        for (int idx = 0; idx < n; idx++) {
            if (lake[idx] <= 0.0f) continue;
            int body = bodies.bodyOf[idx];
            if (body < 0 || !breach[body]) continue;
            float river = riverSurfaceMin[idx];
            if (Float.isFinite(river)) {
                // Stamped by the breaching river: the cell is river bed now.
                lake[idx] = 0.0f;
                waterSurface[idx] = river;
            } else if (elevation[idx] < spill[body]) {
                // Ground below the spill level keeps a residual pool filled to that level.
                lake[idx] = spill[body] - elevation[idx];
                waterSurface[idx] = spill[body];
            } else {
                // Ground above the spill level drains dry.
                lake[idx] = 0.0f;
                waterSurface[idx] = Float.NaN;
            }
        }
    }

    /**
     * [v37-depth-reach-smooth 2026-12-22] Along-chain mean of the depth law over a window aligned
     * with the stamping merge window (half = multiplier x K x radius chain steps, capped by the halo
     * step budget): a depth step shorter than the display footprint cannot survive the footprint
     * merge anyway, so averaging it here removes the residual hard steps at reach-scale slope breaks
     * (lake rims, valley-confinement changes). The walk deliberately crosses lake cells - the lake rim
     * is exactly where the reach slope baseline breaks (reachSlope stops there by design), so that is
     * where the bridge is needed. Reads from a snapshot and writes only its own cell, so the pass is
     * deterministic under HydrologyParallel. A multiplier of 0 disables the pass (bit-equal v36).
     */
    private static float[] smoothDepthAlongReach(float[] depth, int[] channelCells, int[] downstream,
                                                 int[] dominantUpstream, boolean[] visible, float[] radius,
                                                 int stepCap, float widthExaggeration) {
        float multiplier = TerrainDiffusionConfig.riverDepthReachSmoothWidths();
        if (multiplier <= 0.0f) return depth;
        float[] source = depth.clone();
        HydrologyParallel.forEachTask(channelCells.length, position -> {
            int idx = channelCells[position];
            if (source[idx] <= 0.0f) return;
            // Half-window in chain steps: the same display-footprint scale the stamping merge uses.
            int half = (int) Math.floor(multiplier * widthExaggeration * radius[idx]);
            if (half > stepCap) half = stepCap;
            if (half < 1) return; // window of one cell: nothing to average
            float sum = source[idx];
            int count = 1;
            // Downstream walk (the sole successor).
            int cur = downstream[idx];
            for (int step = 0; step < half && cur >= 0; step++) {
                if (!visible[cur] || source[cur] <= 0.0f) break;
                sum += source[cur];
                count++;
                cur = downstream[cur];
            }
            // Upstream walk (the dominant contributor - the C2 chain convention).
            cur = dominantUpstream[idx];
            for (int step = 0; step < half && cur >= 0; step++) {
                if (!visible[cur] || source[cur] <= 0.0f) break;
                sum += source[cur];
                count++;
                cur = dominantUpstream[cur];
            }
            depth[idx] = sum / count;
        });
        return depth;
    }

    private static void updateChannelCell(int target, float section, float normalizedLoad, float surface,
                                          float boost, float radius, float depth, float valleyValue,
                                          float[] profile, float[] load, float[] waterSurface,
                                          float[] valley, float[] depthBoost, float[] channelRadius, float[] channelDepth, float[] riverSurfaceMin) {
        valley[target] = Math.max(valley[target], valleyValue);
        if (section <= 0.0f) return;
        // [river-redo] merge the stamping disk's radius: every wet cell ends up holding the local
        // channel half-width (physical: display K is not baked in - see stampChannelPoint).
        // [v22] the carver's depth law reads channelDepth, not this radius.
        channelRadius[target] = Math.max(channelRadius[target], radius);
        channelDepth[target] = Math.max(channelDepth[target], depth); // [river-redo] depth max-merges exactly like the radius
        // [v37-pond-breach] the lowest river surface offered to this wet cell; the pond-breach pass reads it as the spill level. NaN-guarded: the level solver hands out NaN outside the network.
        if (Float.isFinite(surface) && (!Float.isFinite(riverSurfaceMin[target]) || surface < riverSurfaceMin[target])) {
            riverSurfaceMin[target] = surface;
        }
        int sectionOrder = Float.compare(section, profile[target]);
        boolean strongerSection = sectionOrder > 0;
        boolean exactTieWithLowerSurface = sectionOrder == 0
                && (!Float.isFinite(waterSurface[target]) || surface < waterSurface[target]);
        // Load aggregation is commutative, and exact section ties choose the downstream
        // (lower) surface. The result therefore stays identical across thread schedules.
        load[target] = Math.max(load[target], normalizedLoad);
        if (strongerSection || exactTieWithLowerSurface) {
            profile[target] = section;
            depthBoost[target] = boost;
        }
        // [v30-level-merge] the water surface no longer follows the section winner: it takes the
        // running max on its own, so a stronger-but-lower trunk stamp cannot knock a tributary's
        // higher level down a whole metre in one step (the cross-channel water wall). Max-merge
        // is commutative, so thread-schedule determinism is preserved.
        if (Float.isFinite(surface)
                && (!Float.isFinite(waterSurface[target]) || surface > waterSurface[target])) {
            waterSurface[target] = surface;
        }
    }

    /**
     * Channel radius in grid cells from the drainage area via a real-world width law.
     * [river-redo] W(A) = CHANNEL_WIDTH_COEF_M * A^CHANNEL_WIDTH_EXP metres over the
     * runoff-weighted catchment A (km2): ~1.1 m at the 0.18 km2 visibility threshold,
     * ~14 m at 100 km2, ~88 m at 1e4 km2, ~550 m at 1e6 km2. The old law sat 50-75x
     * too fat in metres and saturated at the 16-pixel cap, which produced the constant
     * trunk width and killed small streams; this replaces it at the river-channel sites
     * (supersedes the 079 pixel trick there; lakes keep their pixel budget).
     * [v22-display-k 2026-12-09] pure physical law: river.width_exaggeration (K) no longer
     * multiplies in here; K widens only the stamping footprint (see stampChannelPoint), so the
     * width-driven depth and water levels stay physical.
     */
    private static float radiusPixels(float flow, float elevationM, float metres) {
        float widthM = CHANNEL_WIDTH_COEF_M * (float) Math.pow(Math.max(1.0e-4f, flow), CHANNEL_WIDTH_EXP);
        float normalizedLoad = normalizedLoad(flow);
        float highAltitude = smoothRange(650.0f, 2600.0f, elevationM);
        float headwater = 1.0f - normalizedLoad;
        widthM *= 1.0f - 0.48f * highAltitude * headwater; // [river-redo] high-altitude shrink kept from the old law
        widthM = Math.max(MIN_CHANNEL_RADIUS_M * 2.0f, Math.min(MAX_CHANNEL_RADIUS_M * 2.0f, widthM));
        return widthM * 0.5f / metres; // [river-redo] metres -> cells; scale semantics ride on metres itself
    }

    /**
     * [river-redo] Width-to-depth ratio of a reach, a live function instead of the old constant:
     * steep mountain steps stay shallow, gentle lowland trunks run deep, and larger discharges
     * get proportionally wider-and-shallower (downstream hydraulic geometry). Unclamped since v20
     * (max 2026-12-08: no manual limits - former [8,120] window removed).
     * [v22-manning 2026-12-09] slope exponent 0.5 -> 0.3 per the uniform-flow (Manning) depth law
     * D ~ S^-0.3; the old 0.5 over-deepened gentle lowlands by ~4x.
     * [v36-bank-stability 2026-12-18] one floor returns, with physics this time: the ratio never drops
     * below WDR_BANK_FLOOR (alluvial bank stability). Manning's tail diverges as S^-0.3, but real flat
     * rivers answer by widening or aggrading - never by carving W/D < 8 slots.
     */
    private static float widthDepthRatio(float flowKm2, float slope, float braidedGate, float braidedWdrBoost) {
        float dischargeTerm = (float) Math.pow(Math.max(1.0e-4f, flowKm2) / WDR_FLOW_REF_KM2, WDR_FLOW_EXP);
        float slopeTerm = (float) Math.pow(Math.max(1.0e-5f, slope) / WDR_SLOPE_REF, WDR_SLOPE_EXP);
        // [v39-braided-wdr 2026-12-23] the braided-state gate lifts the ratio before the bank floor
        // clamps (input-side: braided-domain reaches are expected wide and shallow; the floor keeps
        // guarding every other reach). gate 0 or boost 0 => factor exactly 1.0f => bit-identical v38.
        float braidedFactor = 1.0f + braidedWdrBoost * braidedGate;
        return Math.max(WDR_BANK_FLOOR, WDR_BASE * dischargeTerm * slopeTerm * braidedFactor); // [wdr-v20 2026-12-08] unclamped per max - no manual limits // [v36-bank-stability 2026-12-18] superseded - the bank floor returns with physics behind it, see WDR_BANK_FLOOR
    }

    /**
     * [v39-braided-wdr 2026-12-23] Braided-state gate on the discriminator axis S x A^-exp vs C
     * (BRAIDED-DESIGN.md): ratio = S x A^exp / C, smoothstep in log-ratio space from 1 (single
     * thread) up to transition (full braided-domain WDR lift). Pure static function, no hidden
     * state, so the parallel depth pass and the calibration logger share one gate definition.
     * The slope arrives from the caller - the reachSlope baseline in channelDepths, the domain
     * the Phase 0 C calibration lives in (the v38 de-meandering gate uses its own tangent-walk
     * slope in shapeReaches because P0 does not exist at that stage: one physical discriminator,
     * two measurement domains, each threshold calibrated in its own domain).
     */
    private static float braidedGate(float slope, float flowKm2, float slopeRef, float transition, float flowExp) {
        if (slopeRef <= 0.0f) return 0.0f; // pass-off escape hatch: 0 = single-thread law everywhere
        float ratio = slope * (float) Math.pow(Math.max(1.0f, flowKm2), flowExp) / slopeRef;
        if (ratio >= transition) return 1.0f;
        if (ratio <= 1.0f) return 0.0f;
        float t = (float) (Math.log(ratio) / Math.log(transition));
        return t * t * (3.0f - 2.0f * t);
    }

    /**
     * [river-redo] Per channel-cell centre depth in metres, computed once here — the network owns
     * discharge, longitudinal slope and valley confinement — and consumed by both the water-level
     * solver and the carver: depth = confined width / widthDepthRatio, floored at 0.3 m, times the
     * confinement boost (width lost to confinement returns as depth, kept from the old carver).
     * Replaces the two drifted duplicates: the solver's W/WIDTH_DEPTH_RATIO copy (no steepness, no
     * boost) and the carver's copy (with both). This is the single source of truth.
     * [v35-profile-first 2026-12-18] the slope is a reach baseline now, not the one-step
     * downstream difference: reachSlope walks the trunk chain both ways over halfBaselineM per
     * side, so periodic dead-flat valley floors (the 500-1500 m stretches of the weir case)
     * read the surrounding relief instead of pinning the 5e-5 floor, and depth stays continuous
     * along the reach. The profile source is the P0 (freeboard-free) level pass, which breaks
     * the old depth->level->depth circularity.
     */
    private static float[] channelDepths(float[] profile, int[] downstream, int[] dominantUpstream,
                                         float[] accumulation, int[] channelCells, float[] radius, float[] boost,
                                         boolean[] visible, float[] lake, int stepCap, float halfBaselineM,
                                         int width, float pixelSizeM, float widthExaggeration,
                                         float[] gateOut) { // [v40-braided-weave] gate persisted for the weave passes (null = weaving off)
        float[] depth = new float[radius.length];
        float metres = Math.max(1.0f, pixelSizeM);
        // [v39-braided-wdr 2026-12-23] braided-state config hoisted once per pass, mirroring the v38
        // meander-gate hoist. The gate slopes read the reachSlope baseline this loop already computes
        // (C=0.09 was calibrated in that exact domain, BRAIDED-DESIGN.md Phase 0); the exponent key
        // is shared with the v38 gate (river.meander_gate_flow_exp) because both gates sit on the
        // same physical discriminator axis. boost 0 or slopeRef 0 = pass off, bit-identical v38.
        final float braidedSlopeRef = TerrainDiffusionConfig.braidedSlopeRef();
        final float braidedTransition = TerrainDiffusionConfig.braidedTransition();
        final float braidedWdrBoost = TerrainDiffusionConfig.braidedWdrBoost();
        final float braidedFlowExp = TerrainDiffusionConfig.meanderGateFlowExp();
        final boolean braidedActive = braidedSlopeRef > 0.0f && braidedWdrBoost > 0.0f;
        HydrologyParallel.forEachTask(channelCells.length, position -> {
            int idx = channelCells[position];
            float slope = reachSlope(profile, idx, downstream, dominantUpstream, visible, lake,
                    stepCap, halfBaselineM, width, pixelSizeM);
            float widthM = 2.0f * radius[idx] * metres;
            float gate = braidedActive
                    ? braidedGate(slope, accumulation[idx], braidedSlopeRef, braidedTransition, braidedFlowExp)
                    : 0.0f;
            if (gateOut != null) gateOut[idx] = gate; // [v40-braided-weave] gate out (reachSlope domain, the calibrated one; budget and weave passes read this field)
            float centreDepthM = Math.max(0.3f, widthM / widthDepthRatio(accumulation[idx], slope, gate, braidedWdrBoost));
            if (boost[idx] > 1.0f) centreDepthM *= boost[idx]; // width lost to confinement returns as depth (kept)
            depth[idx] = centreDepthM;
        });
        // [v37-depth-reach-smooth 2026-12-22] bridge the residual hard depth steps (lake rims, confinement breaks) with an along-chain mean over the stamping merge window.
        return smoothDepthAlongReach(depth, channelCells, downstream, dominantUpstream, visible, radius,
                stepCap, widthExaggeration);
    }

    /**
     * [v25-calibration 2026-12-10] One INFO line per window: min / median / max over all channel cells
     * of the depth chain - flow (accumulation km2), slope ([v35] the reach baseline on the P0
     * profile, same source channelDepths uses), width-depth ratio, confined radius in metres,
     * confinement boost and final depth. Field calibration data: screenshot a river in-game,
     * match it against these numbers, then retune WDR_BASE / WDR_SLOPE_REF / WDR_SLOPE_EXP once
     * against real terrain instead of guessing.
     */
    private static void logChannelCalibration(int j0, int i0, int[] channelCells, float[] accumulation,
            float[] profile, int[] downstream, int[] dominantUpstream, boolean[] visible, float[] lake,
            int stepCap, float halfBaselineM, float[] radius, float[] boost, float[] depth,
            int width, float pixelSizeM) {
        int count = channelCells.length;
        if (count == 0) return;
        float metres = Math.max(1.0f, pixelSizeM);
        // [v39-braided-wdr] the rows must record the ratio the depth law actually used, so the
        // same gate inputs (reachSlope-domain slope, shared exponent) are hoisted here too.
        final float braidedSlopeRef = TerrainDiffusionConfig.braidedSlopeRef();
        final float braidedTransition = TerrainDiffusionConfig.braidedTransition();
        final float braidedWdrBoost = TerrainDiffusionConfig.braidedWdrBoost();
        final float braidedFlowExp = TerrainDiffusionConfig.meanderGateFlowExp();
        final boolean braidedActive = braidedSlopeRef > 0.0f && braidedWdrBoost > 0.0f;
        float[] flows = new float[count];
        float[] slopes = new float[count];
        float[] ratios = new float[count];
        float[] radii = new float[count];
        float[] boosts = new float[count];
        float[] depths = new float[count];
        for (int position = 0; position < count; position++) {
            int idx = channelCells[position];
            flows[position] = accumulation[idx];
            slopes[position] = reachSlope(profile, idx, downstream, dominantUpstream, visible, lake,
                    stepCap, halfBaselineM, width, pixelSizeM);
            // [v39-braided-wdr] gate included so the logged WDR matches what channelDepths used
            float gate = braidedActive
                    ? braidedGate(slopes[position], flows[position], braidedSlopeRef, braidedTransition, braidedFlowExp)
                    : 0.0f;
            ratios[position] = widthDepthRatio(flows[position], slopes[position], gate, braidedWdrBoost);
            radii[position] = radius[idx] * metres; // cells -> metres, matching channelDepths widthM
            boosts[position] = boost[idx];
            depths[position] = depth[idx];
        }
        Arrays.sort(flows);
        Arrays.sort(slopes);
        Arrays.sort(ratios);
        Arrays.sort(radii);
        Arrays.sort(boosts);
        Arrays.sort(depths);
        LOG.info("FluvialRiverNetwork.calibration ({}, {}) cells={} flowKm2[min/med/max]={} slopeM={}"
                        + " wdr={} radiusM={} boost={} depthM={}",
                j0, i0, count, fmt3(flows), fmt3(slopes), fmt3(ratios), fmt3(radii), fmt3(boosts), fmt3(depths));
    }

    /** [v25-calibration] "min/med/max" of a pre-sorted array, three significant digits each. */
    private static String fmt3(float[] sorted) {
        return String.format(java.util.Locale.ROOT, "%.3g/%.3g/%.3g",
                sorted[0], sorted[sorted.length / 2], sorted[sorted.length - 1]);
    }
    /**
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


    private static float normalizedLoad(float flow) {
        return smoothRange(RILL_FLOW, MIN_VISIBLE_FLOW * 18.0f, flow);
    }

    private static float hermite(float p0, float m0, float p1, float m1, float t) {
        float t2 = t * t;
        float t3 = t2 * t;
        return (2.0f * t3 - 3.0f * t2 + 1.0f) * p0
                + (t3 - 2.0f * t2 + t) * m0
                + (-2.0f * t3 + 3.0f * t2) * p1
                + (t3 - t2) * m1;
    }

    /**
     * Production flood: identical algorithm and pop order to {@link #runPriorityFloodSequential},
     * but the frontier heap stores {@code (sortableFloatBits(filled) << 32) | cellIndex} packed
     * keys in a 4-ary {@link LongMinHeap}, so each heap comparison is one long compare with no
     * dependent loads into the 5M-element {@code filled[]} array (which is what dominated the
     * reference heap's cost). The packed key order equals {@code IntMinHeap}'s comparator
     * (priority, then index) exactly, so filled/downstream/order are bit-identical; verified by
     * {@link HydrologyFloodValidation}.
     */
    static PriorityFlood runPriorityFloodFast(float[] elevation, int height, int width) {
        int n = height * width;
        boolean[] visited = new boolean[n];
        float[] filled = new float[n];
        int[] downstream = new int[n];
        int[] order = new int[n];
        Arrays.fill(downstream, -1);
        FloodFrontier queue = new FloodFrontier();
        for (int r = 0; r < height; r++) {
            for (int c = 0; c < width; c++) {
                int idx = r * width + c;
                boolean edge = r == 0 || c == 0 || r == height - 1 || c == width - 1;
                boolean ocean = elevation[idx] <= SEA_LEVEL_METERS;
                if ((!edge && !ocean) || visited[idx]) continue;
                visited[idx] = true;
                filled[idx] = elevation[idx];
                queue.add(packFloodKey(elevation[idx], idx));
            }
        }
        int orderSize = 0;
        int lastRow = height - 1;
        int lastCol = width - 1;
        while (!queue.isEmpty()) {
            int idx = queue.pollIndex();
            order[orderSize++] = idx;
            // filled[idx] cannot change under us: idx is already visited, and only unvisited
            // neighbours are ever written, so hoisting the load out of the neighbour loop is exact.
            float here = filled[idx];
            int r = idx / width;
            int c = idx - r * width;
            if (r > 0 && r < lastRow && c > 0 && c < lastCol) {
                // Interior cell: all eight neighbours are in range and are exactly the k=0..7
                // indices in the same order, so the bounds checks and DR/DC loads are pure
                // overhead. This is the hottest loop in the flood.
                int up = idx - width;
                int down = idx + width;
                visitFloodNeighbor(up - 1, idx, here, elevation, filled, downstream, visited, queue);
                visitFloodNeighbor(up, idx, here, elevation, filled, downstream, visited, queue);
                visitFloodNeighbor(up + 1, idx, here, elevation, filled, downstream, visited, queue);
                visitFloodNeighbor(idx - 1, idx, here, elevation, filled, downstream, visited, queue);
                visitFloodNeighbor(idx + 1, idx, here, elevation, filled, downstream, visited, queue);
                visitFloodNeighbor(down - 1, idx, here, elevation, filled, downstream, visited, queue);
                visitFloodNeighbor(down, idx, here, elevation, filled, downstream, visited, queue);
                visitFloodNeighbor(down + 1, idx, here, elevation, filled, downstream, visited, queue);
            } else {
                for (int k = 0; k < 8; k++) {
                    int nr = r + DR[k];
                    int nc = c + DC[k];
                    if (nr < 0 || nr >= height || nc < 0 || nc >= width) continue;
                    visitFloodNeighbor(nr * width + nc, idx, here, elevation, filled, downstream, visited, queue);
                }
            }
        }
        return new PriorityFlood(filled, downstream, order, orderSize);
    }

    /**
     * Claims one unvisited neighbour for the flood. Split out of
     * {@link #runPriorityFloodFast} only so the interior and border paths can share it; the
     * body is the original loop body verbatim, {@link Math#max} included -- the ternary form
     * differs from it when {@code elevation[ni]} is NaN.
     */
    private static void visitFloodNeighbor(int ni, int idx, float here, float[] elevation, float[] filled,
                                           int[] downstream, boolean[] visited, FloodFrontier queue) {
        if (visited[ni]) return;
        visited[ni] = true;
        downstream[ni] = idx;
        float fill = Math.max(elevation[ni], here);
        filled[ni] = fill;
        queue.add(packFloodKey(fill, ni));
    }

    /**
     * Packs a priority and cell index into one long whose signed ordering equals
     * {@code (Float.compare(priority), then Integer.compare(index))}: the float bits are made
     * order-preserving under integer comparison (sign-magnitude to two's complement), and the
     * non-negative index occupies the low 32 bits.
     */
    private static long packFloodKey(float priority, int index) {
        int bits = Float.floatToIntBits(priority);
        bits ^= (bits >> 31) & 0x7FFFFFFF;
        return ((long) bits << 32) | (index & 0xFFFFFFFFL);
    }

    /**
     * Guard half-width, in ulps of the double result, around the float rounding boundary.
     *
     * <p>{@code sqrt(dx*dx + dy*dy)} is correctly rounded to a double, so it differs from the
     * infinitely precise hypotenuse by at most ~2.5 ulps for the operand range this class uses
     * (coordinate differences, so the squares are exact at &lt;=48 bits and the sum carries a
     * single 2^-53 relative rounding). A window of 2^20 ulps is 400000x that bound, so whenever
     * the two disagree about which float to round to, we are inside the window and fall back.</p>
     */
    private static final int HYPOT_GUARD_ULPS = 1 << 20;

    /**
     * Exactly {@code (float) Math.hypot(dx, dy)} for this class's operands, but computed with a
     * hardware sqrt except within {@link #HYPOT_GUARD_ULPS} of a float rounding boundary, where it
     * defers to {@link Math#hypot}. {@code Math.hypot} is a software routine an order of magnitude
     * slower than sqrt and it is called once per channel-disc cell, which is the single hottest
     * line in the river rasteriser.
     */
    static float hypotFloat(float dx, float dy) {
        double squared = (double) dx * dx + (double) dy * dy;
        double q = Math.sqrt(squared);
        int low = (int) (Double.doubleToRawLongBits(q) & 0x1FFFFFFFL);
        int delta = low - 0x10000000;
        if (delta > -HYPOT_GUARD_ULPS && delta < HYPOT_GUARD_ULPS) {
            return (float) Math.hypot(dx, dy);
        }
        return (float) q;
    }

    /**
     * Reference, single-threaded implementation. Kept for validation of
     * {@link #runPriorityFloodParallel} and {@link #runPriorityFloodFast};
     * {@link #build} no longer calls this directly.
     */
    static PriorityFlood runPriorityFloodSequential(float[] elevation, int height, int width) {
        int n = height * width;
        boolean[] visited = new boolean[n];
        float[] filled = new float[n];
        int[] downstream = new int[n];
        int[] order = new int[n];
        Arrays.fill(downstream, -1);
        IntMinHeap queue = new IntMinHeap(filled, n, height, width);
        for (int r = 0; r < height; r++) {
            for (int c = 0; c < width; c++) {
                int idx = r * width + c;
                boolean edge = r == 0 || c == 0 || r == height - 1 || c == width - 1;
                boolean ocean = elevation[idx] <= SEA_LEVEL_METERS;
                if ((!edge && !ocean) || visited[idx]) continue;
                visited[idx] = true;
                filled[idx] = elevation[idx];
                queue.add(idx);
            }
        }
        int orderSize = 0;
        while (!queue.isEmpty()) {
            int idx = queue.poll();
            order[orderSize++] = idx;
            int r = idx / width;
            int c = idx - r * width;
            for (int k = 0; k < 8; k++) {
                int nr = r + DR[k];
                int nc = c + DC[k];
                if (nr < 0 || nr >= height || nc < 0 || nc >= width) continue;
                int ni = nr * width + nc;
                if (visited[ni]) continue;
                visited[ni] = true;
                downstream[ni] = idx;
                filled[ni] = Math.max(elevation[ni], filled[idx]);
                queue.add(ni);
            }
        }
        return new PriorityFlood(filled, downstream, order, orderSize);
    }

    private static final int MIN_STRIP_ROWS = 64;

    /**
     * Fixed cap on row strips for the parallel flood. Deliberately not derived from the worker
     * count: the strip decomposition affects drainage tie-breaking in flat regions, so deriving
     * it from available CPUs would make world generation machine-dependent. With a fixed cap the
     * same grid always decomposes identically; machines with fewer cores simply process the
     * strips with less parallelism.
     */
    private static final int MAX_FLOOD_STRIPS = 16;

    /**
     * Row blocks the flat-identification pass splits into. Fixed rather than CPU-derived so the
     * flat numbering -- and therefore the generated drainage -- is the same on every machine.
     */
    private static final int MAX_FLAT_BLOCKS = 64;


    /**
     * Replaces the drainage directions the flood assigned inside flat surfaces.
     *
     * <p>Priority-flood gives every cell the neighbour that first reached it, which on a surface
     * of exactly equal values is decided purely by the heap's tie-break -- the cell index. The
     * frontier then sweeps row-major, so a flat drains along its rows: accumulation piles into a
     * handful of dead-straight, evenly spaced parallel lines that the channel pass rasterises as
     * rivers. Lake surfaces are exactly flat by construction (one depression fills to exactly one
     * spill value), so any terrain with lakes or filled basins grows these.
     *
     * <p>This is the flat-resolution scheme of Barnes, Lehman &amp; Mulla (2014): build two
     * breadth-first distance fields inside each flat -- one from the edges where it spills out,
     * one from the edges where higher ground drains in -- and route each cell to the neighbour
     * lowest on a potential combining them, {@code 3 * spillDistance - inflowDistance}. Flow then
     * heads for the spill point while preferring the line furthest from wherever higher ground
     * pours in, which is the way water actually crosses a pan.
     *
     * <p>The filled surface is untouched; only {@code downstream} and the traversal order change,
     * and only for cells the flood routed sideways along a flat rather than downhill. Every
     * rewritten link points either out of the flat to strictly lower ground or to a strictly
     * smaller {@code (potential, index)} pair within it, so the result stays acyclic.
     */
    static void resolveFlatDrainage(float[] elevation, PriorityFlood flood, int height, int width) {
        float[] filled = flood.filledSurface();
        int[] downstream = flood.downstream();
        int n = height * width;

        // Flat identification, in two parallel row-block passes with a sequential prefix between
        // them. flatId numbering is defined as "ascending cell index over flat cells"; contiguous
        // row blocks taken in ascending block order, offset by the exclusive prefix of their
        // counts, reproduce exactly that enumeration for any block count, so the numbering is
        // independent of how the work is split. hasNeighborAtSameLevel is a pure read of `filled`.
        // The block count is derived from the grid, never from the CPU count, so the result is
        // machine-independent like the rest of the pipeline.
        int[] flatId = new int[n];
        int blocks = Math.max(1, Math.min(MAX_FLAT_BLOCKS, height / 8));
        int[] blockRowStart = new int[blocks + 1];
        for (int b = 0; b <= blocks; b++) blockRowStart[b] = (int) ((long) height * b / blocks);
        int[] blockCount = new int[blocks];
        HydrologyParallel.forEachTask(blocks, b -> {
            int count = 0;
            int to = blockRowStart[b + 1] * width;
            for (int idx = blockRowStart[b] * width; idx < to; idx++) {
                boolean flat = elevation[idx] > SEA_LEVEL_METERS
                        && hasNeighborAtSameLevel(filled, idx, height, width);
                flatId[idx] = flat ? 1 : -1;
                if (flat) count++;
            }
            blockCount[b] = count;
        });
        int[] blockBase = new int[blocks + 1];
        for (int b = 0; b < blocks; b++) blockBase[b + 1] = blockBase[b] + blockCount[b];
        int flatCount = blockBase[blocks];
        if (flatCount == 0) return;

        int[] flatCell = new int[flatCount];
        HydrologyParallel.forEachTask(blocks, b -> {
            int at = blockBase[b];
            int to = blockRowStart[b + 1] * width;
            for (int idx = blockRowStart[b] * width; idx < to; idx++) {
                if (flatId[idx] > 0) {
                    flatCell[at] = idx;
                    flatId[idx] = at++;
                }
            }
        });

        // Seed detection for both distance fields in one parallel 8-neighbour sweep. The original
        // per-field loops each asked "is there any in-range neighbour strictly lower / strictly
        // higher than me"; both answers come out of the same sweep, and both are pure functions of
        // (filled, flatCell[f]).
        boolean[] seedSpill = new boolean[flatCount];
        boolean[] seedInflow = new boolean[flatCount];
        HydrologyParallel.forEachIndex(0, flatCount, f -> {
            int idx = flatCell[f];
            int r = idx / width;
            int c = idx - r * width;
            float here = filled[idx];
            boolean lower = false;
            boolean higher = false;
            for (int k = 0; k < 8; k++) {
                int nr = r + DR[k];
                int nc = c + DC[k];
                if (nr < 0 || nr >= height || nc < 0 || nc >= width) continue;
                float neighbor = filled[nr * width + nc];
                if (neighbor < here) lower = true;
                else if (neighbor > here) higher = true;
            }
            seedSpill[f] = lower;
            seedInflow[f] = higher;
        });

        // The two breadth-first passes write disjoint arrays and read only immutable inputs, so
        // running them at the same time cannot make them interact. Each stays single-threaded and
        // FIFO internally, which is what keeps its hop counts exact.
        int[] distanceToSpill = new int[flatCount];
        int[] distanceFromInflow = new int[flatCount];
        HydrologyParallel.forEachTask(2, s -> spreadFlatDistance(filled, flatId, flatCell,
                s == 0 ? distanceToSpill : distanceFromInflow,
                s == 0 ? seedSpill : seedInflow, height, width));

        // The weights are what make this safe rather than merely plausible. Neighbouring cells'
        // distances differ by at most one step each, so giving the spill distance a weight of 3
        // leaves it dominant over both the inflow term and the jitter combined: any cell still
        // short of the spill edge is guaranteed a strictly lower-potential neighbour closer to it.
        // Every flat cell therefore has a descending path out, which is what rules out cycles and
        // interior sinks -- weighting the inflow term higher instead pools flow in the middle of
        // the flat and erases the river through it.
        //
        // The inflow term then only breaks ties between cells equally far from the spill,
        // preferring the one furthest from where higher ground drains in, so channels favour the
        // flat's medial axis. Both distances are breadth-first hop counts whose iso-lines are
        // octagons rather than circles, so each potential also carries a sub-step jitter keyed to
        // the cell's coordinates: too small to reorder the gradient, big enough to keep the
        // metric's diagonal seams from becoming channels in their own right.
        int[] potential = new int[flatCount];
        HydrologyParallel.forEachIndex(0, flatCount, f -> {
            if (distanceToSpill[f] == UNREACHABLE) return;
            int idx = flatCell[f];
            int inflow = distanceFromInflow[f] == UNREACHABLE ? 0 : distanceFromInflow[f];
            int r = idx / width;
            potential[f] = FLAT_POTENTIAL_STEPS * (3 * distanceToSpill[f] - inflow)
                    + flatJitter(r, idx - r * width);
        });

        // No sort. The assignment below reads only immutable arrays plus downstream[idx], and
        // writes only downstream[idx]; flatCell is injective, so no two iterations touch the same
        // cell and none can observe another's write. The acyclicity test compares the immutable
        // `potential` values, never a loop position, so the ordering the counting sort used to
        // impose was never load-bearing -- it only made the "strictly earlier" test look like a
        // statement about visit order.
        HydrologyParallel.forEachIndex(0, flatCount, f -> {
            if (distanceToSpill[f] == UNREACHABLE) return;
            int idx = flatCell[f];
            int current = downstream[idx];
            // Only sideways links are the problem. A cell the flood already sent downhill, and a
            // root, are both left exactly as they were: this pass must not become a second,
            // weaker flow router for terrain that never needed one.
            if (current < 0 || filled[current] < filled[idx]) return;

            int spill = lowestLowerNeighbor(filled, idx, height, width);
            if (spill >= 0) {
                downstream[idx] = spill;
                return;
            }
            int best = -1;
            int bestPotential = 0;
            int r = idx / width;
            int c = idx - r * width;
            for (int k = 0; k < 8; k++) {
                int nr = r + DR[k];
                int nc = c + DC[k];
                if (nr < 0 || nr >= height || nc < 0 || nc >= width) continue;
                int ni = nr * width + nc;
                int nf = flatId[ni];
                if (nf < 0 || filled[ni] != filled[idx] || distanceToSpill[nf] == UNREACHABLE) continue;
                // Strictly earlier in the sort order, which is what makes the result acyclic.
                if (potential[nf] > potential[f] || (potential[nf] == potential[f] && ni >= idx)) continue;
                if (best < 0 || potential[nf] < bestPotential
                        || (potential[nf] == bestPotential && ni < best)) {
                    best = ni;
                    bestPotential = potential[nf];
                }
            }
            // Keeping the flood's link when nothing better exists matters: dropping it would turn
            // the cell into a root and silently truncate every river draining through it.
            if (best >= 0) downstream[idx] = best;
        });

        flood.setOrderSize(buildTopologicalOrder(downstream, n, flood.order()));
    }

    /**
     * A flat cell no breadth-first pass reached. For the spill distance this means the flat has no
     * way out at all, which only happens against the domain edge; those cells keep the flood's own
     * links rather than being rerouted into a sink.
     */
    private static final int UNREACHABLE = Integer.MAX_VALUE;

    /** Sub-step spread of the flat potential's jitter. */
    private static final int FLAT_POTENTIAL_STEPS = 24;

    /** Deterministic per-cell jitter in {@code [0, FLAT_POTENTIAL_STEPS)}; world seed independent
     * so a flat resolves the same way wherever its tile boundaries happen to fall. */
    private static int flatJitter(int row, int col) {
        int h = row * 0x27D4EB2D + col * 0x165667B1;
        h ^= h >>> 15;
        h *= 0x2545F491;
        h ^= h >>> 13;
        return (h >>> 8) % FLAT_POTENTIAL_STEPS;
    }

    private static boolean hasNeighborAtSameLevel(float[] filled, int idx, int height, int width) {
        int r = idx / width;
        int c = idx - r * width;
        for (int k = 0; k < 8; k++) {
            int nr = r + DR[k];
            int nc = c + DC[k];
            if (nr < 0 || nr >= height || nc < 0 || nc >= width) continue;
            if (filled[nr * width + nc] == filled[idx]) return true;
        }
        return false;
    }

    /** The lowest strictly-lower neighbour, i.e. where this cell spills out of its flat. */
    private static int lowestLowerNeighbor(float[] filled, int idx, int height, int width) {
        int r = idx / width;
        int c = idx - r * width;
        int best = -1;
        for (int k = 0; k < 8; k++) {
            int nr = r + DR[k];
            int nc = c + DC[k];
            if (nr < 0 || nr >= height || nc < 0 || nc >= width) continue;
            int ni = nr * width + nc;
            if (filled[ni] >= filled[idx]) continue;
            if (best < 0 || filled[ni] < filled[best]) best = ni;
        }
        return best;
    }

    /**
     * Breadth-first distance across each flat from its spill edges ({@code towardsSpill}) or from
     * the edges higher ground drains into. Steps never leave a cell's own level, so each flat is
     * measured independently without a separate component search.
     */
    private static void spreadFlatDistance(float[] filled, int[] flatId, int[] flatCell,
                                          int[] distance, boolean[] seeds, int height, int width) {
        int flatCount = flatCell.length;
        Arrays.fill(distance, UNREACHABLE);
        int[] queue = new int[flatCount];
        int head = 0;
        int tail = 0;
        for (int f = 0; f < flatCount; f++) {
            if (seeds[f]) {
                distance[f] = 0;
                queue[tail++] = f;
            }
        }
        while (head < tail) {
            int f = queue[head++];
            int idx = flatCell[f];
            int r = idx / width;
            int c = idx - r * width;
            for (int k = 0; k < 8; k++) {
                int nr = r + DR[k];
                int nc = c + DC[k];
                if (nr < 0 || nr >= height || nc < 0 || nc >= width) continue;
                int ni = nr * width + nc;
                int nf = flatId[ni];
                if (nf < 0 || filled[ni] != filled[idx]) continue;
                if (distance[nf] != UNREACHABLE) continue;
                distance[nf] = distance[f] + 1;
                queue[tail++] = nf;
            }
        }
    }

    private static boolean isTrueSeed(int r, int c, int height, int width, float elevationValue) {
        return r == 0 || c == 0 || r == height - 1 || c == width - 1 || elevationValue <= SEA_LEVEL_METERS;
    }

    /**
     * Flood plus flat drainage, as a unit. Reused by {@link CoarseDrainageProvider} for the coarse
     * pass so both resolutions share the exact same drainage guarantees.
     *
     * <p>Uses {@link #runPriorityFloodFast}, which reproduces {@link #runPriorityFloodSequential}
     * exactly -- filled surface, {@code downstream} and order alike. {@link
     * #runPriorityFloodParallel} must not be used here: it agrees on the filled surface but leaves
     * roughly two thirds of land cells with no {@code downstream} link at all (measured 65% on real
     * terrain, 42-74% on synthetic), so flow never accumulates through them and rivers break off
     * mid-channel. Fast costs nothing for that correctness -- 0.53s against parallel's 0.41s on a
     * 2304x2304 window, against ~23s for the whole tile.</p>
     */
    static PriorityFlood runDrainage(float[] elevation, int height, int width) {
        long t0 = System.nanoTime();
        PriorityFlood flood = runPriorityFloodFast(elevation, height, width);
        long t1 = System.nanoTime();
        resolveFlatDrainage(elevation, flood, height, width);
        long t2 = System.nanoTime();
        LOG.info("FluvialRiverNetwork.runDrainage n={} phases (ms): flood={} flatDrainage={}",
                elevation.length, millis(t0, t1), millis(t1, t2));
        return flood;
    }

    /**
     * Parallel priority-flood via row-strip domain decomposition, in four phases:
     *
     * <p><b>1.</b> Every strip is flooded independently in parallel using only true seeds (each
     * strip's own left/right columns always qualify -- a row-strip spans the full width -- so
     * this alone is already exact for any cell whose true optimum doesn't need to leave its
     * strip). This gives a safe, non-circular baseline for every cell, including border cells.
     *
     * <p><b>2.</b> Each strip builds a <em>boundary dendrogram</em> in parallel: a union-find
     * sweep over the strip's cells in increasing (elevation, index) order, recording a merge
     * node whenever two components that each contain a cut-row cell unite. By the minimum
     * spanning tree minimax-path property (an MST path is a bottleneck-optimal path for
     * <em>every</em> pair -- the single-linkage dendrogram is exactly the MST's merge tree),
     * the elevation of the lowest common ancestor of two cut-row cells in this tree equals the
     * true bottleneck cost of the best path between them through the strip's interior. This
     * replaces an earlier virtual "pass-through node" shortcut based on a single-source flood
     * tree, which lacked the all-pairs property (disproved empirically by MstTheoremCheck) and
     * also ignored re-entrant paths through the outermost strips. It is the same mathematical
     * object as the watershed spillover graph in Barnes (2016), "Parallel Priority-Flood
     * depression filling for trillion cell digital elevation models", specialized to give
     * pairwise boundary transitions directly.
     *
     * <p><b>3.</b> The boundary cells of every cut, together with all dendrogram merge nodes,
     * form a graph solved with an ordinary priority-flood -- reusing {@link IntMinHeap} with
     * lazy deletion (a node can be pushed more than once; only its first pop, which is
     * necessarily its true minimum, is acted on) -- seeded from phase 1's baseline. Edges are
     * the real grid edges crossing each cut, plus the dendrogram tree edges: entering a node
     * costs {@code max(currentValue, nodeElevation)}, where a merge node's elevation is its
     * merge height and a leaf's is its cell elevation. A path leaf-up-to-LCA-down-to-leaf
     * therefore accumulates exactly the pairwise bottleneck. Because every node is finalized
     * exactly once, in increasing cost order, no cyclic reinforcement between adjacent strips
     * is possible.
     *
     * <p><b>4.</b> Every strip re-floods in parallel, seeding true seeds plus phase 3's resolved
     * boundary values -- except a boundary cell whose best value arrived through the dendrogram
     * (through-strip), which is left unseeded and instead rediscovered by ordinary propagation
     * from its same-strip source seeds. This sidesteps reconstructing the geometric path by
     * hand: the flood's own propagation finds it, and assigns those cells an interior-consistent
     * downstream link in the process.
     *
     * <p><b>Not fit for use, and not used.</b> The claim below -- that it differs from
     * {@link #runPriorityFloodSequential} only in tie-breaking across flat lake surfaces -- holds
     * for the filled surface but not for {@code downstream}: this leaves 42-74% of interior land
     * cells with {@code downstream == -1}, against zero for the sequential and fast floods, which
     * severs flow accumulation and fragments the river network. {@link #runDrainage} therefore
     * calls {@link #runPriorityFloodFast}. Kept only so {@link HydrologyFloodValidation} can keep
     * measuring it.
     *
     * <p>The one behavioral difference from {@link #runPriorityFloodSequential} is in perfectly
     * flat filled regions (lake surfaces): when several neighbors tie for the minimum crossing
     * cost, this may pick a different (still valid) one than the single global heap's tie-breaking
     * would have, so the specific drainage path through a flat surface can differ. Filled values
     * never differ (all operations are max/min compositions of elevations -- no arithmetic).
     * See {@code HydrologyProvider.ALGORITHM_VERSION}, bumped alongside this change.
     */
    static PriorityFlood runPriorityFloodParallel(float[] elevation, int height, int width) {
        int n = height * width;
        int stripCount = Math.max(1, Math.min(MAX_FLOOD_STRIPS, height / MIN_STRIP_ROWS));

        int[] stripStart = new int[stripCount + 1];
        for (int i = 0; i <= stripCount; i++) {
            stripStart[i] = (int) ((long) height * i / stripCount);
        }

        // Phase 1: true-seeds-only baseline, every strip independent and parallel.
        boolean[] baseVisited = new boolean[n];
        float[] baseFilled = new float[n];
        int[] baseDownstream = new int[n];
        Arrays.fill(baseDownstream, -1);
        HydrologyParallel.forEachTask(stripCount, s -> floodStrip(
                elevation, height, width, stripStart[s], stripStart[s + 1], true, null, null,
                baseVisited, baseFilled, baseDownstream, null));

        if (stripCount == 1) {
            int[] order = new int[n];
            int orderSize = buildTopologicalOrder(baseDownstream, n, order);
            return new PriorityFlood(baseFilled, baseDownstream, order, orderSize);
        }

        int cuts = stripCount - 1;

        // Boundary node layout: per cut, width "above" nodes then width "below" nodes.
        int totalBoundaryNodes = cuts * 2 * width;
        int[] boundaryCellOf = new int[totalBoundaryNodes];
        int[] cellToBoundaryNode = new int[n];
        Arrays.fill(cellToBoundaryNode, -1);
        int nodeIdx = 0;
        for (int cut = 0; cut < cuts; cut++) {
            int aboveRow = stripStart[cut + 1] - 1;
            int belowRow = stripStart[cut + 1];
            for (int c = 0; c < width; c++) {
                int cell = aboveRow * width + c;
                boundaryCellOf[nodeIdx] = cell;
                cellToBoundaryNode[cell] = nodeIdx;
                nodeIdx++;
            }
            for (int c = 0; c < width; c++) {
                int cell = belowRow * width + c;
                boundaryCellOf[nodeIdx] = cell;
                cellToBoundaryNode[cell] = nodeIdx;
                nodeIdx++;
            }
        }

        // Phase 2: per-strip boundary dendrograms (exact through-strip bottlenecks).
        // The shared union-find arrays are safe: strips' row ranges are disjoint.
        StripDendrogram[] dendrograms = new StripDendrogram[stripCount];
        int[] unionParent = new int[n];
        int[] unionTreeNode = new int[n];
        int[] fStripStartDen = stripStart;
        HydrologyParallel.forEachTask(stripCount, s -> dendrograms[s] = buildStripDendrogram(
                elevation, width, fStripStartDen[s], fStripStartDen[s + 1],
                s > 0 ? width : 0, s < stripCount - 1 ? width : 0,
                cellToBoundaryNode, unionParent, unionTreeNode));

        // Assign merge nodes global ids after the boundary nodes and flatten the trees.
        int totalMergeNodes = 0;
        for (StripDendrogram dendrogram : dendrograms) totalMergeNodes += dendrogram.mergeCount;
        int totalNodes = totalBoundaryNodes + totalMergeNodes;
        int[] treeParent = new int[totalNodes];
        Arrays.fill(treeParent, -1);
        float[] mergeElevation = new float[totalMergeNodes];
        int[] mergeChildA = new int[totalMergeNodes];
        int[] mergeChildB = new int[totalMergeNodes];
        int mergeOffset = 0;
        for (StripDendrogram dendrogram : dendrograms) {
            int stripBase = totalBoundaryNodes + mergeOffset;
            for (int m = 0; m < dendrogram.mergeCount; m++) {
                mergeElevation[mergeOffset + m] = dendrogram.mergeElev[m];
                int childA = StripDendrogram.toGlobal(dendrogram.childA[m], stripBase);
                int childB = StripDendrogram.toGlobal(dendrogram.childB[m], stripBase);
                mergeChildA[mergeOffset + m] = childA;
                mergeChildB[mergeOffset + m] = childB;
                treeParent[childA] = stripBase + m;
                treeParent[childB] = stripBase + m;
            }
            mergeOffset += dendrogram.mergeCount;
        }

        // Phase 3: solve the boundary+dendrogram graph exactly via an ordinary priority-flood.
        float[] boundaryFilled = new float[totalNodes];
        // -1 = own baseline (phase 1) is already optimal; -2 = through-strip via the dendrogram
        // (left unseeded in phase 4 and rediscovered by propagation); >=0 = the specific
        // cross-cut neighbor cell that provided this value. Merge-node entries are unused.
        int[] boundaryFromCell = new int[totalNodes];
        Arrays.fill(boundaryFromCell, -1);
        boolean[] boundaryFinal = new boolean[totalNodes];
        for (int node = 0; node < totalBoundaryNodes; node++) {
            boundaryFilled[node] = baseFilled[boundaryCellOf[node]];
        }
        for (int node = totalBoundaryNodes; node < totalNodes; node++) {
            boundaryFilled[node] = Float.POSITIVE_INFINITY;
        }
        // Lazy-deletion Dijkstra over immutable (value, node) packed keys: a node is pushed
        // again each time it improves and only its first (minimal) pop is acted on. The keys
        // MUST be snapshots -- a heap that reads priorities live from boundaryFilled (as
        // IntMinHeap does) silently corrupts its invariant when a value decreases after
        // insertion, which was observed to finalize nodes out of order.
        LongMinHeap boundaryQueue = new LongMinHeap(Math.max(1024, totalNodes), Integer.MAX_VALUE);
        for (int node = 0; node < totalBoundaryNodes; node++) {
            boundaryQueue.add(packFloodKey(boundaryFilled[node], node));
        }

        while (!boundaryQueue.isEmpty()) {
            int node = (int) boundaryQueue.poll();
            if (boundaryFinal[node]) continue;
            boundaryFinal[node] = true;
            float value = boundaryFilled[node];

            if (node >= totalBoundaryNodes) {
                // Merge node: relax both children (descending the tree toward other leaves).
                int mergeIdx = node - totalBoundaryNodes;
                relaxTreeNode(mergeChildA[mergeIdx], value, totalBoundaryNodes, boundaryCellOf,
                        elevation, mergeElevation, boundaryFilled, boundaryFromCell, boundaryFinal, boundaryQueue);
                relaxTreeNode(mergeChildB[mergeIdx], value, totalBoundaryNodes, boundaryCellOf,
                        elevation, mergeElevation, boundaryFilled, boundaryFromCell, boundaryFinal, boundaryQueue);
            } else {
                // Real boundary cell: relax direct cross-cut grid neighbors.
                int cell = boundaryCellOf[node];
                int c = cell - (cell / width) * width;
                int cut = nodeCutIndex(node, width);
                boolean above = isAboveNode(node, width);
                int otherRow = above ? stripStart[cut + 1] : stripStart[cut + 1] - 1;

                for (int dc = -1; dc <= 1; dc++) {
                    int nc = c + dc;
                    if (nc < 0 || nc >= width) continue;
                    int neighborCell = otherRow * width + nc;
                    int neighborNode = cellToBoundaryNode[neighborCell];
                    if (neighborNode < 0 || boundaryFinal[neighborNode]) continue;
                    float candidate = Math.max(elevation[neighborCell], value);
                    if (candidate < boundaryFilled[neighborNode]) {
                        boundaryFilled[neighborNode] = candidate;
                        boundaryFromCell[neighborNode] = cell;
                        boundaryQueue.add(packFloodKey(candidate, neighborNode));
                    }
                }
            }

            // Ascend the dendrogram (both leaves and merge nodes have a parent merge node).
            int parent = treeParent[node];
            if (parent >= 0 && !boundaryFinal[parent]) {
                float candidate = Math.max(value, mergeElevation[parent - totalBoundaryNodes]);
                if (candidate < boundaryFilled[parent]) {
                    boundaryFilled[parent] = candidate;
                    boundaryQueue.add(packFloodKey(candidate, parent));
                }
            }
        }

        // Phase 4: final re-flood per strip using phase 3's resolved boundary values, parallel.
        // Dendrogram-sourced (-2) columns are left unseeded: their optimal path runs through
        // their own strip's interior from other (seeded) boundary cells, so ordinary
        // propagation rediscovers both their value and an interior-consistent downstream link.
        float[][] finalTopSeed = new float[stripCount][];
        float[][] finalBottomSeed = new float[stripCount][];
        for (int s = 0; s < stripCount; s++) {
            if (s > 0) {
                finalTopSeed[s] = new float[width];
                int belowNodeBase = (s - 1) * 2 * width + width;
                for (int c = 0; c < width; c++) {
                    int node = belowNodeBase + c;
                    finalTopSeed[s][c] = boundaryFromCell[node] == -2 ? Float.POSITIVE_INFINITY : boundaryFilled[node];
                }
            }
            if (s < stripCount - 1) {
                finalBottomSeed[s] = new float[width];
                int aboveNodeBase = s * 2 * width;
                for (int c = 0; c < width; c++) {
                    int node = aboveNodeBase + c;
                    finalBottomSeed[s][c] = boundaryFromCell[node] == -2 ? Float.POSITIVE_INFINITY : boundaryFilled[node];
                }
            }
        }

        boolean[] visited = new boolean[n];
        float[] filled = new float[n];
        int[] downstream = new int[n];
        Arrays.fill(downstream, -1);
        int[] fStripStart2 = stripStart;
        float[][] fFinalTopSeed = finalTopSeed;
        float[][] fFinalBottomSeed = finalBottomSeed;
        HydrologyParallel.forEachTask(stripCount, s -> floodStrip(
                elevation, height, width, fStripStart2[s], fStripStart2[s + 1], true,
                fFinalTopSeed[s], fFinalBottomSeed[s], visited, filled, downstream, null));

        for (int cut = 0; cut < cuts; cut++) {
            int aboveRow = stripStart[cut + 1] - 1;
            int belowRow = stripStart[cut + 1];
            for (int c = 0; c < width; c++) {
                int aboveCell = aboveRow * width + c;
                if (!isTrueSeed(aboveRow, c, height, width, elevation[aboveCell])) {
                    int from = boundaryFromCell[cellToBoundaryNode[aboveCell]];
                    if (from != -2) downstream[aboveCell] = from >= 0 ? from : baseDownstream[aboveCell];
                }
                int belowCell = belowRow * width + c;
                if (!isTrueSeed(belowRow, c, height, width, elevation[belowCell])) {
                    int from = boundaryFromCell[cellToBoundaryNode[belowCell]];
                    if (from != -2) downstream[belowCell] = from >= 0 ? from : baseDownstream[belowCell];
                }
            }
        }

        int[] order = new int[n];
        int orderSize = buildTopologicalOrder(downstream, n, order);
        return new PriorityFlood(filled, downstream, order, orderSize);
    }

    /** Node layout: per cut, {@code width} "above" nodes followed by {@code width} "below" nodes. */
    private static int nodeCutIndex(int node, int width) {
        return node / (2 * width);
    }

    private static boolean isAboveNode(int node, int width) {
        return (node % (2 * width)) < width;
    }

    /**
     * Floods rows [rowStart, rowEnd) only; never crosses into a neighboring strip.
     *
     * @param includeTrueSeeds whether ordinary border/ocean cells (see {@link #isTrueSeed}) seed
     *                         the flood; {@code false} restricts seeding to the provided
     *                         top/bottom seed rows only.
     * @param originTag        if non-null, receives -- for every visited cell -- the column of the
     *                         top/bottom-row seed its flood chain originated from. Unused by the
     *                         current phases; kept for diagnostic reuse.
     */
    private static void floodStrip(float[] elevation, int height, int width, int rowStart, int rowEnd,
                                    boolean includeTrueSeeds, float[] topSeedValues, float[] bottomSeedValues,
                                    boolean[] visited, float[] filled, int[] downstream, int[] originTag) {
        LongMinHeap queue = new LongMinHeap(Math.max(1024, 4 * ((rowEnd - rowStart) + width)),
                (rowEnd - rowStart) * width);
        for (int r = rowStart; r < rowEnd; r++) {
            for (int c = 0; c < width; c++) {
                int idx = r * width + c;
                boolean seed = includeTrueSeeds && isTrueSeed(r, c, height, width, elevation[idx]);
                float seedValue = elevation[idx];
                if (!seed && r == rowStart && topSeedValues != null && Float.isFinite(topSeedValues[c])) {
                    seed = true;
                    seedValue = topSeedValues[c];
                }
                if (!seed && r == rowEnd - 1 && bottomSeedValues != null && Float.isFinite(bottomSeedValues[c])) {
                    seed = true;
                    seedValue = bottomSeedValues[c];
                }
                if (!seed) continue;
                visited[idx] = true;
                filled[idx] = seedValue;
                if (originTag != null) originTag[idx] = c;
                queue.add(packFloodKey(seedValue, idx));
            }
        }
        while (!queue.isEmpty()) {
            int idx = (int) queue.poll();
            int r = idx / width;
            int c = idx - r * width;
            for (int k = 0; k < 8; k++) {
                int nr = r + DR[k];
                int nc = c + DC[k];
                if (nr < rowStart || nr >= rowEnd || nc < 0 || nc >= width) continue;
                int ni = nr * width + nc;
                if (visited[ni]) continue;
                visited[ni] = true;
                downstream[ni] = idx;
                float fill = Math.max(elevation[ni], filled[idx]);
                filled[ni] = fill;
                if (originTag != null) originTag[ni] = originTag[idx];
                queue.add(packFloodKey(fill, ni));
            }
        }
    }

    /**
     * Per-strip single-linkage merge tree over the strip's cut-row cells. Children encode:
     * {@code >= 0} a global boundary node id (leaf), {@code <= -2} a local merge node
     * {@code -(m + 2)}; -1 means none.
     */
    private static final class StripDendrogram {
        static final StripDendrogram EMPTY = new StripDendrogram(new float[0], new int[0], new int[0], 0);

        final float[] mergeElev;
        final int[] childA;
        final int[] childB;
        final int mergeCount;

        StripDendrogram(float[] mergeElev, int[] childA, int[] childB, int mergeCount) {
            this.mergeElev = mergeElev;
            this.childA = childA;
            this.childB = childB;
            this.mergeCount = mergeCount;
        }

        static int toGlobal(int encodedChild, int stripBase) {
            return encodedChild >= 0 ? encodedChild : stripBase + (-encodedChild - 2);
        }
    }

    /**
     * Union-find sweep over one strip's cells in increasing (elevation, index) order. A merge
     * node is recorded at the activating cell's elevation whenever two components that each
     * already contain a cut-row cell unite; by the MST minimax-path property that elevation is
     * the exact bottleneck cost between any leaf of one component and any leaf of the other.
     * The sweep stops as soon as every cut-row cell is activated and connected.
     *
     * @param unionParent  shared scratch (strip row ranges are disjoint): union-find parent
     *                     per cell, -1 = not yet activated
     * @param unionTreeNode shared scratch: for a union-find root, its component's current tree
     *                      node in {@link StripDendrogram} child encoding (-1 = no leaf yet)
     */
    private static StripDendrogram buildStripDendrogram(float[] elevation, int width,
                                                        int rowStart, int rowEnd,
                                                        int topLeafCount, int bottomLeafCount,
                                                        int[] cellToBoundaryNode,
                                                        int[] unionParent, int[] unionTreeNode) {
        int leafCount = topLeafCount + bottomLeafCount;
        if (leafCount == 0) {
            return StripDendrogram.EMPTY;
        }
        int base = rowStart * width;
        int stripCells = (rowEnd - rowStart) * width;

        long[] sweepOrder = new long[stripCells];
        for (int i = 0; i < stripCells; i++) {
            int idx = base + i;
            sweepOrder[i] = packFloodKey(elevation[idx], idx);
        }
        Arrays.sort(sweepOrder);

        Arrays.fill(unionParent, base, base + stripCells, -1);
        Arrays.fill(unionTreeNode, base, base + stripCells, -1);

        float[] mergeElev = new float[Math.max(1, leafCount - 1)];
        int[] childA = new int[mergeElev.length];
        int[] childB = new int[mergeElev.length];
        int mergeCount = 0;
        int bearingComponents = 0;
        int activatedLeaves = 0;

        for (int i = 0; i < stripCells; i++) {
            int idx = (int) sweepOrder[i];
            unionParent[idx] = idx;
            int leafNode = cellToBoundaryNode[idx];
            if (leafNode >= 0) {
                unionTreeNode[idx] = leafNode;
                bearingComponents++;
                activatedLeaves++;
            }
            int r = idx / width;
            int c = idx - r * width;
            for (int k = 0; k < 8; k++) {
                int nr = r + DR[k];
                int nc = c + DC[k];
                if (nr < rowStart || nr >= rowEnd || nc < 0 || nc >= width) continue;
                int ni = nr * width + nc;
                if (unionParent[ni] < 0) continue;
                int rootA = findUnionRoot(unionParent, idx);
                int rootB = findUnionRoot(unionParent, ni);
                if (rootA == rootB) continue;
                int treeA = unionTreeNode[rootA];
                int treeB = unionTreeNode[rootB];
                unionParent[rootB] = rootA;
                if (treeA != -1 && treeB != -1) {
                    mergeElev[mergeCount] = elevation[idx];
                    childA[mergeCount] = treeA;
                    childB[mergeCount] = treeB;
                    unionTreeNode[rootA] = -(mergeCount + 2);
                    mergeCount++;
                    bearingComponents--;
                } else if (treeB != -1) {
                    unionTreeNode[rootA] = treeB;
                }
            }
            if (activatedLeaves == leafCount && bearingComponents <= 1) {
                break;
            }
        }
        return new StripDendrogram(mergeElev, childA, childB, mergeCount);
    }

    private static int findUnionRoot(int[] unionParent, int cell) {
        int root = cell;
        while (unionParent[root] != root) {
            unionParent[root] = unionParent[unionParent[root]];
            root = unionParent[root];
        }
        return root;
    }

    /** Relax one dendrogram child during the phase-3 solve (descending toward other leaves). */
    private static void relaxTreeNode(int target, float sourceValue, int totalBoundaryNodes,
                                      int[] boundaryCellOf, float[] elevation, float[] mergeElevation,
                                      float[] boundaryFilled, int[] boundaryFromCell,
                                      boolean[] boundaryFinal, LongMinHeap boundaryQueue) {
        if (boundaryFinal[target]) return;
        float enterCost = target < totalBoundaryNodes
                ? elevation[boundaryCellOf[target]]
                : mergeElevation[target - totalBoundaryNodes];
        float candidate = Math.max(sourceValue, enterCost);
        if (candidate < boundaryFilled[target]) {
            boundaryFilled[target] = candidate;
            if (target < totalBoundaryNodes) {
                boundaryFromCell[target] = -2;
            }
            boundaryQueue.add(packFloodKey(candidate, target));
        }
    }

    /**
     * Rebuilds a valid flood order (every cell's downstream target appears earlier than the cell
     * itself) from a complete {@code downstream[]}, via BFS from the roots (downstream == -1).
     * Needed because the parallel flood's cross-strip overrides are applied after all per-strip
     * floods finish, so no single strip's local order is globally valid on its own.
     */
    private static int buildTopologicalOrder(int[] downstream, int n, int[] order) {
        int[] childCount = new int[n];
        for (int idx = 0; idx < n; idx++) {
            int d = downstream[idx];
            if (d >= 0) childCount[d]++;
        }
        int[] childStart = new int[n + 1];
        for (int idx = 0; idx < n; idx++) {
            childStart[idx + 1] = childStart[idx] + childCount[idx];
        }
        int[] childList = new int[childStart[n]];
        int[] fillPos = childStart.clone();
        for (int idx = 0; idx < n; idx++) {
            int d = downstream[idx];
            if (d >= 0) {
                childList[fillPos[d]++] = idx;
            }
        }

        int[] queue = new int[n];
        int head = 0;
        int tail = 0;
        for (int idx = 0; idx < n; idx++) {
            if (downstream[idx] < 0) queue[tail++] = idx;
        }
        int orderSize = 0;
        while (head < tail) {
            int idx = queue[head++];
            order[orderSize++] = idx;
            for (int k = childStart[idx]; k < childStart[idx + 1]; k++) {
                queue[tail++] = childList[k];
            }
        }
        if (orderSize < n) {
            // Defensive fallback for a pathological, fully-enclosed region with no path to any
            // seed even through neighboring strips (should not occur for real terrain, since every
            // strip's own left/right columns are always true seeds). Treat leftover cells as
            // additional roots so downstream code never hangs or reads a partially built order.
            LOG.warn("FluvialRiverNetwork parallel flood: {} of {} cells had no path to a seed; "
                    + "treating them as roots", n - orderSize, n);
            boolean[] included = new boolean[n];
            for (int i = 0; i < orderSize; i++) included[order[i]] = true;
            for (int idx = 0; idx < n; idx++) {
                if (!included[idx]) {
                    downstream[idx] = -1;
                    order[orderSize++] = idx;
                }
            }
        }
        return orderSize;
    }

    /** Visible to {@link CoarseDrainageProvider}, which reuses it for the coarse pass without inflow. */
    static float[] accumulateRunoff(float[] elevation, float[] climate, int[] downstream,
                                    int[] order, int orderSize, int height, int width, float pixelSizeM,
                                    BoundaryInflow boundaryInflow) {
        int n = height * width;
        float[] accumulation = new float[n];
        float cellAreaKm2 = (pixelSizeM * pixelSizeM) / 1_000_000.0f;
        HydrologyParallel.forEachIndex(0, n, idx -> {
            accumulation[idx] = elevation[idx] <= SEA_LEVEL_METERS ? 0.0f
                    : localRunoff(idx, elevation[idx], climate, n) * cellAreaKm2;
        });
        if (boundaryInflow != null) {
            int[] cells = boundaryInflow.cellIndices();
            float[] flows = boundaryInflow.flows();
            for (int k = 0; k < cells.length; k++) {
                int cell = cells[k];
                if (cell >= 0 && cell < n) accumulation[cell] += flows[k];
            }
        }
        for (int oi = orderSize - 1; oi >= 0; oi--) {
            int idx = order[oi];
            int down = downstream[idx];
            if (down >= 0) accumulation[down] += accumulation[idx];
        }
        return accumulation;
    }

    private static float localRunoff(int idx, float elevationM, float[] climate, int n) {
        if (climate == null || climate.length < 4 * n) {
            return 0.35f + 0.45f * clamp01(Math.max(0.0f, elevationM) / 2500.0f);
        }
        float temp = climate[idx];
        float precipMm = Math.max(0.0f, climate[2 * n + idx]);
        float precipCv = Math.max(0.0f, climate[3 * n + idx]);
        float altitude = Math.max(0.0f, elevationM);
        float runoffCoefficient = 0.18f + 0.28f * clamp01((precipMm - 350.0f) / 1650.0f);
        runoffCoefficient += 0.10f * clamp01(altitude / 3000.0f);
        runoffCoefficient += temp < 2.0f ? 0.08f : 0.0f;
        runoffCoefficient *= 1.0f + 0.18f * clamp01(precipCv / 120.0f);
        return Math.max(0.035f, precipMm / 1000.0f * runoffCoefficient);
    }

    private static boolean isOceanOrShore(short biome) {
        TerrainBiomeSettlement s = TerrainBiomeRegistry.instance().byIndex(biome);
        if (s == null) return false;
        String kind = s.kind();
        return "OCEAN".equals(kind) || "BEACH".equals(kind);
    }

    private static float smoothValueNoise(long seed, float row, float col, float spacing) {
        return valueNoise(seed, row / spacing, col / spacing);
    }

    private static float valueNoise(long seed, float x, float y) {
        int x0 = fastFloor(x);
        int y0 = fastFloor(y);
        float fx = smoothstep(x - x0);
        float fy = smoothstep(y - y0);
        float a = hashUnit(seed, x0, y0);
        float b = hashUnit(seed, x0 + 1, y0);
        float c = hashUnit(seed, x0, y0 + 1);
        float d = hashUnit(seed, x0 + 1, y0 + 1);
        return lerp(lerp(a, b, fx), lerp(c, d, fx), fy);
    }

    private static float hashUnit(long seed, int x, int y) {
        long value = seed ^ ((long) x * 0x9E3779B97F4A7C15L) ^ ((long) y * 0xC2B2AE3D27D4EB4FL);
        value ^= value >>> 30;
        value *= 0xBF58476D1CE4E5B9L;
        value ^= value >>> 27;
        value *= 0x94D049BB133111EBL;
        value ^= value >>> 31;
        return ((value >>> 40) / (float) (1L << 24)) * 2.0f - 1.0f;
    }

    private static int fastFloor(float value) {
        int integer = (int) value;
        return value < integer ? integer - 1 : integer;
    }

    private static float smoothstep(float value) {
        return value * value * (3.0f - 2.0f * value);
    }

    private static float smoothRange(float edge0, float edge1, float value) {
        if (value <= edge0) return 0.0f;
        if (value >= edge1) return 1.0f;
        return smoothstep((value - edge0) / (edge1 - edge0));
    }

    private static float invLength(float r, float c) {
        float length = hypotFloat(r, c);
        return length > EPS ? 1.0f / length : 0.0f;
    }

    private static float lerp(float a, float b, float t) {
        return a + (b - a) * t;
    }

    private static float clamp01(float value) {
        return Math.max(0.0f, Math.min(1.0f, value));
    }

    private static final class IntMinHeap {
        private final float[] priorities;
        private final int maximumSize;
        private int[] heap;
        private int size;

        IntMinHeap(float[] priorities, int maximumSize, int height, int width) {
            this.priorities = priorities;
            this.maximumSize = maximumSize;
            this.heap = new int[Math.min(maximumSize, Math.max(1024, 4 * (height + width)))];
        }
        boolean isEmpty() { return size == 0; }
        void add(int index) {
            ensureCapacity(size + 1);
            int position = size++;
            while (position > 0) {
                int parent = (position - 1) >>> 1;
                int parentIndex = heap[parent];
                if (compare(parentIndex, index) <= 0) break;
                heap[position] = parentIndex;
                position = parent;
            }
            heap[position] = index;
        }
        int poll() {
            if (size == 0) throw new IllegalStateException("Cannot poll an empty heap");
            int result = heap[0];
            int replacement = heap[--size];
            if (size == 0) return result;
            int position = 0;
            int half = size >>> 1;
            while (position < half) {
                int left = (position << 1) + 1;
                int right = left + 1;
                int child = right < size && compare(heap[right], heap[left]) < 0 ? right : left;
                if (compare(replacement, heap[child]) <= 0) break;
                heap[position] = heap[child];
                position = child;
            }
            heap[position] = replacement;
            return result;
        }
        private int compare(int first, int second) {
            int byPriority = Float.compare(priorities[first], priorities[second]);
            return byPriority != 0 ? byPriority : Integer.compare(first, second);
        }
        private void ensureCapacity(int required) {
            if (required <= heap.length) return;
            if (required > maximumSize) throw new IllegalStateException("Hydrology heap exceeded grid size");
            heap = Arrays.copyOf(heap, Math.min(maximumSize,
                    Math.max(required, heap.length + Math.max(1024, heap.length >>> 1))));
        }
    }

    /**
     * 4-ary min-heap over packed {@code (priority, index)} long keys (see
     * {@link #packFloodKey}). Keys are self-contained, so sift operations never touch the
     * grid arrays; the 4-ary layout roughly halves tree depth versus binary. Since keys are
     * unique, the poll order is the total key order regardless of heap arity.
     */
    /**
     * The flood's frontier: a monotone priority queue with exactly the pop order of a min-heap
     * over {@link #packFloodKey} keys.
     *
     * <p>Priority flood never pushes a cell lower than the one it is spreading from
     * ({@code filled = max(elevation, here)}), so the elevation part of the keys it pops only
     * ever rises. That makes a radix heap possible: keys are binned by the highest bit in which
     * their elevation differs from the last popped elevation, a push is an append, and a pop
     * only has to open the lowest non-empty bin, which holds the next elevation. What the
     * elevation part does not settle is the order among cells at the same elevation, which the
     * heap decided by cell index -- and a flat can receive a lower index after a higher one has
     * been popped. Cells at the current elevation therefore live in a small index-ordered heap
     * of their own, which pops exactly the smallest index present, as the big heap did. Popping
     * from a few thousand equal cells costs a short heap walk; everything else is sequential
     * array traffic instead of a log-depth walk through a five-million-entry heap.</p>
     */
    private static final class FloodFrontier {
        private static final int BUCKETS = 33;
        /** Unsigned, order-preserving image of the elevation of the last popped key. */
        private long lastElevation = 0L;
        private final long[][] bucket = new long[BUCKETS][];
        private final int[] bucketSize = new int[BUCKETS];
        /** Min-heap of the indexes whose elevation equals {@code lastElevation}. */
        private int[] equal = new int[256];
        private int equalSize;
        private int size;

        boolean isEmpty() {
            return size == 0;
        }

        private static long elevationOf(long key) {
            return (key >>> 32) ^ 0x80000000L;
        }

        void add(long key) {
            size++;
            long elevation = elevationOf(key);
            if (elevation == lastElevation) {
                pushEqual((int) key);
                return;
            }
            // elevation > lastElevation: the flood never pushes below what it is spreading from.
            int bin = 64 - Long.numberOfLeadingZeros(elevation ^ lastElevation);
            long[] keys = bucket[bin];
            int count = bucketSize[bin];
            if (keys == null) {
                keys = new long[1024];
                bucket[bin] = keys;
            } else if (count == keys.length) {
                keys = Arrays.copyOf(keys, count << 1);
                bucket[bin] = keys;
            }
            keys[count] = key;
            bucketSize[bin] = count + 1;
        }

        int pollIndex() {
            if (equalSize == 0) refill();
            size--;
            return popEqual();
        }

        /** Opens the lowest non-empty bin: its smallest elevation is the next to pop. */
        private void refill() {
            int bin = 1;
            while (bucketSize[bin] == 0) bin++;
            long[] keys = bucket[bin];
            int count = bucketSize[bin];
            long lowest = Long.MAX_VALUE;
            for (int i = 0; i < count; i++) {
                long elevation = elevationOf(keys[i]);
                if (elevation < lowest) lowest = elevation;
            }
            lastElevation = lowest;
            bucketSize[bin] = 0;
            // Every key here differs from the new last elevation below the bit this bin was
            // keyed on, so all of them land in lower bins (or the equal heap): the bin can be
            // emptied in place.
            for (int i = 0; i < count; i++) {
                long key = keys[i];
                if (elevationOf(key) == lowest) {
                    pushEqual((int) key);
                } else {
                    size--;
                    add(key);
                }
            }
        }

        private void pushEqual(int index) {
            if (equalSize == equal.length) equal = Arrays.copyOf(equal, equalSize << 1);
            int position = equalSize++;
            while (position > 0) {
                int parent = (position - 1) >>> 1;
                int parentIndex = equal[parent];
                if (parentIndex <= index) break;
                equal[position] = parentIndex;
                position = parent;
            }
            equal[position] = index;
        }

        private int popEqual() {
            int result = equal[0];
            int replacement = equal[--equalSize];
            if (equalSize == 0) return result;
            int position = 0;
            int half = equalSize >>> 1;
            while (position < half) {
                int child = (position << 1) + 1;
                int childIndex = equal[child];
                int right = child + 1;
                if (right < equalSize && equal[right] < childIndex) {
                    child = right;
                    childIndex = equal[right];
                }
                if (replacement <= childIndex) break;
                equal[position] = childIndex;
                position = child;
            }
            equal[position] = replacement;
            return result;
        }
    }

    private static final class LongMinHeap {
        private final int maximumSize;
        private long[] heap;
        private int size;

        LongMinHeap(int initialCapacity, int maximumSize) {
            this.maximumSize = maximumSize;
            this.heap = new long[Math.min(maximumSize, Math.max(16, initialCapacity))];
        }
        boolean isEmpty() { return size == 0; }
        void add(long key) {
            ensureCapacity(size + 1);
            int position = size++;
            while (position > 0) {
                int parent = (position - 1) >>> 2;
                long parentKey = heap[parent];
                if (parentKey <= key) break;
                heap[position] = parentKey;
                position = parent;
            }
            heap[position] = key;
        }
        long poll() {
            if (size == 0) throw new IllegalStateException("Cannot poll an empty heap");
            long result = heap[0];
            long replacement = heap[--size];
            if (size == 0) return result;
            int position = 0;
            while (true) {
                int firstChild = (position << 2) + 1;
                if (firstChild >= size) break;
                int lastChild = Math.min(firstChild + 3, size - 1);
                int minChild = firstChild;
                long minKey = heap[firstChild];
                for (int child = firstChild + 1; child <= lastChild; child++) {
                    long childKey = heap[child];
                    if (childKey < minKey) {
                        minKey = childKey;
                        minChild = child;
                    }
                }
                if (replacement <= minKey) break;
                heap[position] = minKey;
                position = minChild;
            }
            heap[position] = replacement;
            return result;
        }
        private void ensureCapacity(int required) {
            if (required <= heap.length) return;
            if (required > maximumSize) throw new IllegalStateException("Hydrology heap exceeded grid size");
            heap = Arrays.copyOf(heap, Math.min(maximumSize,
                    Math.max(required, heap.length + Math.max(1024, heap.length >>> 1))));
        }
    }

    private record CenterlineGeometry(float[] row, float[] col,
                                      float[] tangentRow, float[] tangentCol) {}

    /** Mutable {@code orderSize}: {@link #resolveFlatDrainage} rebuilds the order in place. */
    static final class PriorityFlood {
        final float[] filledSurface;
        final int[] downstream;
        final int[] order;
        private int orderSize;

        PriorityFlood(float[] filledSurface, int[] downstream, int[] order, int orderSize) {
            this.filledSurface = filledSurface;
            this.downstream = downstream;
            this.order = order;
            this.orderSize = orderSize;
        }

        float[] filledSurface() { return filledSurface; }
        int[] downstream() { return downstream; }
        int[] order() { return order; }
        int orderSize() { return orderSize; }
        void setOrderSize(int value) { this.orderSize = value; }
    }

    /**
     * @param valleyInfluence 0..1, how much a cell belongs to a channel's valley floor (1 on the
     *                        centreline, fading to 0 at {@link #VALLEY_INFLUENCE_RADII} radii);
     *                        the carve blends detail noise out of the terrain by it
     * @param depthBoost      per-cell multiplier on channel depth, above 1 where valley
     *                        confinement narrowed the channel; 0 where no channel was stamped
     */
    public record RiverTopology(float[] channelProfile, float[] channelLoad, float[] lakeDepth,
                                float[] waterSurface, float[] valleyInfluence, float[] depthBoost,
                                float[] channelRadius, float[] channelDepth, int height, int width) {
        // [river-redo] channelRadius: local channel half-width in grid cells for every stamped wet
        // cell (merged at stamp time), exported so the carver derives depth from the real width
        // instead of the saturated load proxy.
        // [river-redo] channelDepth: per-cell centre depth in metres, computed once in
        // channelDepths (confined width / widthDepthRatio, times the confinement boost) and
        // max-merged at stamp time exactly like channelRadius; the carver consumes it directly.
        // [v35-profile-first] the slope inside is the reach baseline (see channelDepths).
        static RiverTopology empty(int height, int width) {
            int n = height * width;
            float[] surface = new float[n];
            Arrays.fill(surface, Float.NaN);
            return new RiverTopology(new float[n], new float[n], new float[n], surface,
                    new float[n], new float[n], new float[n], new float[n], height, width);
        }
    }
}
