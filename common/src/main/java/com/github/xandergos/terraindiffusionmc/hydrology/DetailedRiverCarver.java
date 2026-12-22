package com.github.xandergos.terraindiffusionmc.hydrology;

import com.github.xandergos.terraindiffusionmc.pipeline.WorldPipelineModelConfig;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.Arrays;

/** Carves the hydrology topology directly into the final high-resolution terrain. */
public final class DetailedRiverCarver {
    private static final Logger LOG = LoggerFactory.getLogger(DetailedRiverCarver.class);
    private static final int BED_SMOOTHING_PASSES = 2;
    private static final int BANK_SOFTENING_PASSES = 2;
    // [river-redo] the width-to-depth ratio is no longer a constant here: it is a live function of
    // discharge and slope (FluvialRiverNetwork.widthDepthRatio), and the finished depth arrives
    // through RiverTopology.channelDepth (computed once in FluvialRiverNetwork.channelDepths).
    /** [river-redo] Depth tapers as profile^BANK_EXPO so the shoreline wades in instead of a step. */
    private static final float BANK_EXPO = 0.7f;
    private static final float LAKE_MIN_DEPTH_M = 0.75f;
    private static final int[] DR = {-1,-1,-1,0,0,1,1,1};
    private static final int[] DC = {-1,0,1,-1,1,-1,0,1};
    private static final float[] DIST = {
            1.41421356f, 1.0f, 1.41421356f, 1.0f,
            1.0f, 1.41421356f, 1.0f, 1.41421356f
    };

    private DetailedRiverCarver() {}

    /**
     * [v24-depth-split 2026-12-10] Carves channel and lake beds into the detailed elevation.
     * {@code depthGain} is the display-side depth gain (= river.depth_exaggeration G): the stamped
     * footprint is K-widened in FluvialRiverNetwork, and the carved bed is G-deepened here.
     * Width and depth gains are now fully independent knobs (K=width, G=depth) per the v24
     * split [长期记忆: 108]. Physics (channelDepth, waterSurface, the level solver) stays
     * gain-free per the v22 decoupling.
 * {@code depthGain} = 1.0f is bit-identical to the previous behaviour.
 * [v37-carve-min 2026-12-22] Lake and river bed targets are now BOTH evaluated and the deeper
 * carve wins (see the comment at the branch below); the old lake-first priority if/else is gone.
     */
    public static CarvedTerrain carve(float[] detailedElevation, FluvialRiverNetwork.RiverTopology topology,
                                      int height, int width, float metresPerBlock, float depthGain) {
        int n = Math.multiplyExact(height, width);
        float scale = WorldPipelineModelConfig.nativeResolution() / metresPerBlock; // [长期记忆: 079] 刻蚀深度按格量换算乘子(s1=1.0f 位级不变)
        if (detailedElevation.length != n || topology.channelProfile().length != n) {
            throw new IllegalArgumentException("Detailed terrain and hydrology topology shapes differ");
        }
        long t0 = System.nanoTime();
        float[] adjusted = detailedElevation.clone();
        float[] bedTarget = new float[n];
        Arrays.fill(bedTarget, Float.NaN);

        HydrologyParallel.forEachIndex(0, n, idx -> {
            float profile = topology.channelProfile()[idx];
            float lakeDepth = topology.lakeDepth()[idx];
            float surface = topology.waterSurface()[idx];
            // [v37-carve-min 2026-12-22] Lake and river bed targets are both computed and the
            // deeper one wins (min) - the bed-side mirror of the v30 water-surface max-merge:
            // the surface takes the higher stamp, the bed takes the deeper carve. The old
            // priority if/else let any cell with lakeDepth >= LAKE_MIN_DEPTH_M veto its river
            // carve outright, which is the mechanism that left shallow pond beds standing as
            // pillars and sills inside G-deepened channels (the pillar / wide-pond /
            // scattered-pond family). A true lake bowl (13-21 m) still out-deepens the river
            // target and keeps its bed; cells below the lake depth threshold never entered the
            // lake branch before and stay bit-identical now.
            float lakeBed = Float.NaN;
            float riverBed = Float.NaN;
            if (lakeDepth >= LAKE_MIN_DEPTH_M) {
                // The network already shaped the bed: natural fill depth plus a bowl that ramps
                // in from the shore, so shorelines wade in instead of dropping two blocks.
                float lakeDepthBlocks = Math.min(20.0f * scale, lakeDepth / Math.max(1.0f, metresPerBlock)); // [长期记忆: 079] 湖深帽按 s1 基准格
                lakeBed = surface - lakeDepthBlocks * metresPerBlock;
            }
            if (profile > 0.0f) {
                float load = clamp01(topology.channelLoad()[idx]); // [river-redo] kept: it still feeds the cut cap below
                float slope = channelSurfaceSlope(topology.waterSurface(), topology.channelProfile(),
                        idx, height, width, metresPerBlock);
                // [river-redo] steepness now only feeds the excavation cap below; its old depth role
                // (shallow steep beds) moved into FluvialRiverNetwork.widthDepthRatio's slope term.
                float steepness = smoothUnit(clamp01((slope - 0.035f) / 0.18f));
                // [river-redo] depth is computed once in FluvialRiverNetwork.channelDepths — confined
                // width over a discharge/slope-dependent width-to-depth ratio, times the valley
                // confinement boost — and max-merged at stamp time into channelDepth exactly like
                // channelRadius. The carver only consumes it; this replaces the duplicated depth law
                // that used to live here and had drifted from the level solver's copy.
                float centreDepthM = Math.max(0.3f, topology.channelDepth()[idx]);
                float roundedProfile = smoothUnit(smoothUnit(profile));
                // [river-redo] continuous cross-section: depth tapers as profile^BANK_EXPO toward
                // the shoreline, so the bank wades in instead of the old two-step edge wall.
                // [v24-depth-split 2026-12-10] the stamped footprint is K-widened in
                // FluvialRiverNetwork, and the carved bed is G-deepened here: width and
                // depth gains are independent knobs [长期记忆: 108] while channelDepth,
                // waterSurface and the level solver all stay gain-free (v22 decoupling intact).
                float depthBlocks = centreDepthM * depthGain
                        * (float) Math.pow(roundedProfile, BANK_EXPO) / metresPerBlock;

                // A curved footprint may touch a high side-slope. Limit local excavation there
                // instead of cutting a trench merely to force the full nominal width through.
                // [v24-depth-split] the cap rides the same depth gain (G) as the depth it
                // bounds, keeping the anti-trench margin in the display domain; lakes carry no
                // gain in their depth chain, so their cap stays gain-free.
                float maximumCutBlocks = (1.0f + 1.5f * (float) Math.sqrt(load)
                        + 3.5f * roundedProfile) * (1.0f - 0.35f * steepness) * scale
                        * depthGain; // [长期记忆: 079] 刻深上限同乘 [v24] G 接替 K
                float target = surface - depthBlocks * metresPerBlock;
                riverBed = Math.max(target,
                        detailedElevation[idx] - maximumCutBlocks * metresPerBlock);
            }
            if (Float.isNaN(lakeBed) && Float.isNaN(riverBed)) return;
            bedTarget[idx] = Float.isNaN(lakeBed) ? riverBed
                    : Float.isNaN(riverBed) ? lakeBed
                    : Math.min(lakeBed, riverBed); // [v37-carve-min] the deeper carve wins
        });
        long t1 = System.nanoTime();

        float[] bedSmoothingScratch = new float[n];
        for (int pass = 0; pass < BED_SMOOTHING_PASSES; pass++) {
            System.arraycopy(bedTarget, 0, bedSmoothingScratch, 0, n);
            float[] source = bedSmoothingScratch;
            HydrologyParallel.forEachRow(1, height - 1, width, r -> {
                for (int c = 1; c < width - 1; c++) {
                    int idx = r * width + c;
                    if (!Float.isFinite(source[idx])) continue;
                    float sum = source[idx] * 5.0f;
                    float weight = 5.0f;
                    for (int k = 0; k < 8; k++) {
                        int ni = (r + DR[k]) * width + c + DC[k];
                        if (!Float.isFinite(source[ni])) continue;
                        sum += source[ni];
                        weight += 1.0f;
                    }
                    float smoothed = sum / weight;
                    // Smoothing may lift an over-cut step, but must never deepen it into a canyon.
                    bedTarget[idx] = Math.max(source[idx],
                            Math.min(source[idx] + metresPerBlock * 0.30f, smoothed));
                }
            });
        }
        long t2 = System.nanoTime();

        HydrologyParallel.forEachIndex(0, n, idx -> {
            if (Float.isFinite(bedTarget[idx])) adjusted[idx] = Math.min(adjusted[idx], bedTarget[idx]);
        });
        long t3 = System.nanoTime();
        softenChannelBanks(adjusted, detailedElevation, topology.channelProfile(), height, width);
        long t4 = System.nanoTime();

        LOG.info("DetailedRiverCarver.carve n={} phases (ms): depthCompute={} bedSmoothing={} applyBed={} "
                        + "softenBanks={} total={}",
                n, millis(t0, t1), millis(t1, t2), millis(t2, t3), millis(t3, t4), millis(t0, t4));

        return new CarvedTerrain(adjusted, bedTarget);
    }

    /**
     * Lift only the over-cut edge of the wet cross-section toward its natural neighbours. This
     * rounds native-grid steps without expanding the water mask or creating another channel.
     */
    private static void softenChannelBanks(float[] adjusted, float[] naturalElevation,
                                           float[] profile, int height, int width) {
        float[] bankSofteningScratch = new float[adjusted.length];
        for (int pass = 0; pass < BANK_SOFTENING_PASSES; pass++) {
            System.arraycopy(adjusted, 0, bankSofteningScratch, 0, adjusted.length);
            float[] source = bankSofteningScratch;
            HydrologyParallel.forEachRow(1, height - 1, width, r -> {
                for (int c = 1; c < width - 1; c++) {
                    int idx = r * width + c;
                    float bankPosition = clamp01(profile[idx] / 0.34f);
                    if (bankPosition <= 0.0f || bankPosition >= 1.0f) continue;

                    float sum = 0.0f;
                    float weight = 0.0f;
                    for (int k = 0; k < 8; k++) {
                        int ni = (r + DR[k]) * width + c + DC[k];
                        float neighbourWeight = 1.0f / DIST[k];
                        sum += source[ni] * neighbourWeight;
                        weight += neighbourWeight;
                    }
                    float average = sum / weight;
                    if (average <= source[idx]) continue;
                    float bankBand = 4.0f * bankPosition * (1.0f - bankPosition);
                    float softened = source[idx] + (average - source[idx]) * (0.13f * bankBand);
                    adjusted[idx] = Math.min(naturalElevation[idx], softened);
                }
            });
        }
    }

    private static float smoothUnit(float value) {
        value = clamp01(value);
        return value * value * (3.0f - 2.0f * value);
    }

    private static float channelSurfaceSlope(float[] waterSurface, float[] profile, int idx,
                                             int height, int width, float metresPerBlock) {
        int r = idx / width;
        int c = idx - r * width;
        float centre = waterSurface[idx];
        float maximum = 0.0f;
        for (int k = 0; k < 8; k++) {
            int nr = r + DR[k];
            int nc = c + DC[k];
            if (nr < 0 || nr >= height || nc < 0 || nc >= width) continue;
            int neighbour = nr * width + nc;
            if (profile[neighbour] <= 0.0f || !Float.isFinite(waterSurface[neighbour])) continue;
            float distanceM = DIST[k] * Math.max(1.0f, metresPerBlock);
            maximum = Math.max(maximum,
                    Math.abs(centre - waterSurface[neighbour]) / distanceM);
        }
        return maximum;
    }

    private static float clamp01(float value) {
        return Math.max(0.0f, Math.min(1.0f, value));
    }

    private static long millis(long fromNanos, long toNanos) {
        return (toNanos - fromNanos) / 1_000_000L;
    }

    public record CarvedTerrain(float[] adjustedElevation, float[] bedTarget) {
        public float[] cropAdjustedElevation(int row0, int col0, int cropHeight, int cropWidth, int sourceWidth) {
            float[] out = new float[Math.multiplyExact(cropHeight, cropWidth)];
            HydrologyParallel.forEachRow(0, cropHeight, cropWidth, row -> {
                System.arraycopy(adjustedElevation, (row0 + row) * sourceWidth + col0,
                        out, row * cropWidth, cropWidth);
            });
            return out;
        }
    }
}
