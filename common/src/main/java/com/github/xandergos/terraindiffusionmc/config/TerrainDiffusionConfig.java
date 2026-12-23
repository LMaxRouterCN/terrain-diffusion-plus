package com.github.xandergos.terraindiffusionmc.config;

import com.github.xandergos.terraindiffusionmc.platform.Directories;
import com.github.xandergos.terraindiffusionmc.platform.PlatformPaths;

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

public final class TerrainDiffusionConfig {
    private static final String FILE_NAME = "terrain-diffusion-mc.properties";
    // [D4] properties 与 carver_altitudes.json 同住 config/terrain-diffusion-mc/ 子目录, 配置不再散落 config 根
    private static final String CONFIG_DIR = "terrain-diffusion-mc";
    private static final String RESOURCE_PATH = "/" + FILE_NAME;
    private static final Properties PROPERTIES = new Properties();
    private static final String BUILD_VARIANT = readBuildVariant();
    private static final boolean DEFAULT_VALIDATE_MODEL = true;
    private static final int DEFAULT_EXPLORER_PORT = 19801;
    private static final int DEFAULT_TILE_SIZE = 256;
    private static final int DEFAULT_TERRAIN_REGION_CACHE_MAX_MIB = 64;
    private static final int DEFAULT_TERRAIN_REGION_CACHE_MAX_ENTRIES = 32;
    private static final int DEFAULT_PIPELINE_TENSOR_CACHE_MAX_MIB = 64;
    private static final int DEFAULT_HYDROLOGY_TILE_SIZE = 2048;
    private static final int MAX_HYDROLOGY_TILE_SIZE = 8192;
    private static final int DEFAULT_HYDROLOGY_ANALYSIS_HALO = 128;
    private static final int DEFAULT_HYDROLOGY_WORKER_THREADS = 0;
    private static final int MAX_HYDROLOGY_WORKER_THREADS = 64;
    private static final int DEFAULT_INFERENCE_WORKER_THREADS = 0;
    private static final int MAX_INFERENCE_WORKER_THREADS = 16;
    private static final int DEFAULT_DECODER_BATCH_SIZE = 2;
    private static final int MAX_DECODER_BATCH_SIZE = 16;
    private static final int DEFAULT_HYDROLOGY_CACHE_MAX_MIB = 640;
    private static final int DEFAULT_HYDROLOGY_CACHE_MAX_ENTRIES = 20;
    private static final boolean DEFAULT_HYDROLOGY_DISK_CACHE_ENABLED = true;
    private static final int DEFAULT_COARSE_DRAINAGE_CACHE_MAX_MIB = 320;
    private static final int DEFAULT_COARSE_DRAINAGE_CACHE_MAX_ENTRIES = 32;
    private static final boolean DEFAULT_COARSE_DRAINAGE_DISK_CACHE_ENABLED = true;
    private static final boolean DEFAULT_COARSE_DRAINAGE_PREFETCH_ENABLED = true;
    private static final boolean DEFAULT_TERRAIN_TILE_PREFETCH_ENABLED = true;
    private static final boolean DEFAULT_SURFACE_FEATURES_ENABLED = true;
    private static final boolean DEFAULT_LIFT_CARVERS = true;
    private static final boolean DEFAULT_CAVE_DENSITY_COMPENSATION = true;
    private static final boolean DEFAULT_BUNDLED_CAVE_MOD_ENABLED = true;
    private static final boolean DEFAULT_CARVERS_REACH_SUMMITS = true;
    private static final boolean DEFAULT_SNOW_DEPTH_SCALING = true;
    private static final int DEFAULT_SNOW_MAX_LAYERS_OVER_VEGETATION = 6;
    private static final boolean DEFAULT_MOUNTAIN_CAVERNS = true;
    private static final float DEFAULT_MOUNTAIN_CAVERN_CHANCE_PERCENT = 15f;
    private static final boolean DEFAULT_SURFACE_SHELL = true;
    private static final int DEFAULT_SURFACE_SHELL_THICKNESS = 30;
    /**
     * Whole world by default: Sengoku Jidai rethemes the 64 vanilla biomes globally, so confining
     * its own 15 biomes to a sub-region would read as an inconsistency (Japanese-looking forests
     * everywhere, hot springs only in one corner) rather than as a region.
     */
    private static final float DEFAULT_JAPAN_REGION_SHARE = 1.0f;
    private static final boolean DEFAULT_SENGOKU_SURFACE_RULES = true;
    private static final boolean DEFAULT_WARM_MOUNTAINS_ENABLED = true;
    /** C per km the warm-mountain belts ease the lapse rate towards; -6.5 is the normal rate. */
    private static final float DEFAULT_WARM_MOUNTAIN_LAPSE_C_PER_KM = -1.5f;
    /**
     * Fallback for {@code world_scale.default}. 2 is the scale every world generated before the
     * per-world scale record existed was built at, so it is the only value that can never seam.
     */
    private static final int DEFAULT_WORLD_SCALE = 2;
    /** [river-redo] Fallback for {@code river.width_exaggeration}: 1.0 leaves the physical width law untouched. */
    private static final float DEFAULT_RIVER_WIDTH_EXAGGERATION = 1.0f;
    /** [v24] Fallback for {@code river.depth_exaggeration}: 1.0 leaves the physical depth law untouched. */
    private static final float DEFAULT_RIVER_DEPTH_EXAGGERATION = 1.0f;

    // [v28-meander-spectrum 2026-12-11] meander shape is configured per-world now: wavelength
    // follows Leopold scaling (lambda = 11 W) and amplitude = min(1.6 W, 0.42 valley width),
    // both stretched by display K; the five fixed noise bands are retired (FluvialRiverNetwork).
    /** [v28] Fallback for river.meander_wavelength_widths: meander wavelength in channel widths (Leopold scaling). */
    private static final float DEFAULT_MEANDER_WAVELENGTH_WIDTHS = 11.0f;
    /** [v28] Fallback for river.meander_amplitude_widths: amplitude in channel widths; 1.6 keeps bend radius ~2 W and sinuosity ~1.36. */
    private static final float DEFAULT_MEANDER_AMPLITUDE_WIDTHS = 1.6f;
    /** [v28] Fallback for river.meander_valley_fraction: the meander belt share of the valley floor. */
    private static final float DEFAULT_MEANDER_VALLEY_FRACTION = 0.42f;
    /** [v28] Fallback for river.meander_min_wavelength_px: a wavelength shorter than this many pixels cannot be resolved on the grid, and the reach runs straight. */
    private static final int DEFAULT_MEANDER_MIN_WAVELENGTH_PX = 8;

    // [v31-three-freedom 2026-12-12] the shoreline gains its three morphological freedoms,
    // all scaled by channel width W like the v28 quartet: a curvature second band,
    // along-reach width modulation, and two-bank asymmetry. Each pair is its own config so
    // any single freedom can be zeroed for one-at-a-time attribution tests.
    /** [v31] Curvature second band wavelength in channel widths (mid-frequency meanders). */
    private static final float DEFAULT_MEANDER_SECOND_WAVELENGTH_WIDTHS = 8.0f;
    /** [v31] Curvature second band amplitude in channel widths (~1/4 of the main band energy). */
    private static final float DEFAULT_MEANDER_SECOND_AMPLITUDE_WIDTHS = 0.25f;
    /** [v31] Along-reach width modulation amplitude as a fraction of the law width. */
    private static final float DEFAULT_RIVER_WIDTH_MODULATION_FRACTION = 0.15f;
    /** [v31] Along-reach width modulation wavelength in channel widths. */
    private static final float DEFAULT_RIVER_WIDTH_MODULATION_WAVELENGTH_WIDTHS = 7.0f;
    /** [v31] Cut (outer) bank radius modulation fraction; short wavelength cuts in. */
    private static final float DEFAULT_BANK_OUTER_FRACTION = 0.08f;
    /** [v31] Cut (outer) bank modulation wavelength in channel widths. */
    private static final float DEFAULT_BANK_OUTER_WAVELENGTH_WIDTHS = 2.5f;
    /** [v31] Point-bar (inner) bank radius modulation fraction; long wavelength slopes gently. */
    private static final float DEFAULT_BANK_INNER_FRACTION = 0.05f;
    /** [v31] Point-bar (inner) bank modulation wavelength in channel widths. */
    private static final float DEFAULT_BANK_INNER_WAVELENGTH_WIDTHS = 6.0f;

    /** [v32] Fallback for river.tributary_merge_angle_deg: the oblique entry angle (degrees) a parallel-band tributary is re-shaped to enter its host; 0 disables the reshape pass. */
    private static final float DEFAULT_TRIBUTARY_MERGE_ANGLE_DEG = 30.0f;

    /** [v35-profile-first 2026-12-18] Fallback for river.reach_slope_baseline_m: the metres baseline the reach slope walks both ways along the trunk chain (half each side, halo step-capped). Replaces the v33 smoothing default (that pass is removed in v35); the slot's config key, TileKey field and disk path segment change with it. */
    private static final float DEFAULT_RIVER_REACH_SLOPE_BASELINE_M = 2000.0f;
    /** [v37-pond-breach 2026-12-22] Fallback for river.pond_breach_threshold_m: a pond whose surface sits more than this many metres above the lowest river surface stamped over it breaches and drains to that spill level. 5 m = one display block on the s1 grid, the same tolerance the v30 water-surface merge accepts. 0 disables the pass. */
    private static final float DEFAULT_RIVER_POND_BREACH_THRESHOLD_M = 5.0f;
    /** [v37-depth-reach-smooth 2026-12-22] Fallback for river.depth_reach_smooth_widths: half-window of the along-chain depth smoothing in display footprints (value x K x radius, halo step-capped), aligned with the stamping merge window so a depth step shorter than the footprint is averaged out. 0 disables the pass (bit-equal v36 depth chain). */
    private static final float DEFAULT_RIVER_DEPTH_REACH_SMOOTH_WIDTHS = 1.0f;
    /** [v34] Fallback for river.centerline_spline_cutoff_widths: centreline spline window in display footprints; 0 disables the pass. [v34-audit 2026-12-17] Wide-river saturation: the half-window is capped at floor((halo-1)/sqrt(2)) chain steps (89 at halo=128), so wide rivers pin at the cap and ignore this value - the effective wide-river window knob is hydrology.analysis_halo. Active domain: streams below the cap + the 0 master switch. */
    private static final float DEFAULT_RIVER_CENTERLINE_SPLINE_CUTOFF_WIDTHS = 3.5f;

    /** [v38-steep-straight 2026-12-23] Fallback for river.meander_gate_enabled: master switch of the steep-slope
     * de-meandering gate. Real mountain streams (steep + small) run straight or faintly curved; the gate fades
     * both meander bands' amplitude (wavelengths untouched) as the axis slope x accumulation^-exp rises.
     * false = bit-identical v37. */
    private static final boolean DEFAULT_MEANDER_GATE_ENABLED = true;
    /** [v38] Fallback for river.meander_gate_slope_low: axis value (slope x accumulation^-exp) below which the
     * gate stays 1, full meander. */
    private static final float DEFAULT_MEANDER_GATE_SLOPE_LOW = 0.002f;
    /** [v38] Fallback for river.meander_gate_slope_high: axis value above which the gate is 0, straight reach;
     * log-space smoothstep between low and high. */
    private static final float DEFAULT_MEANDER_GATE_SLOPE_HIGH = 0.01f;
    /** [v38] Fallback for river.meander_gate_flow_exp: accumulation exponent of the axis (0.44 Leopold-style
     * discharge scaling, calibratable); 0 collapses the axis to pure slope. */
    private static final float DEFAULT_MEANDER_GATE_FLOW_EXP = 0.44f;

    // [v39-braided-wdr 2026-12-23] braided-river state law: the van den Berg discriminator
    // S = C x A^-exp (Phase 0 calibrated C in the reachSlope domain, BRAIDED-DESIGN.md) opens a
    // WDR lift so braided-domain reaches go wide and shallow; the rest of the depth law and the
    // v38 de-meandering gate stay untouched. The exponent is shared with the v38 gate
    // (river.meander_gate_flow_exp): one physical discriminator axis, two gates. boost 0 or C 0
    // = pass off, bit-identical v38.
    /** [v39] Fallback for river.braided_slope_ref: discriminator constant C; 0 disables the pass. */
    private static final float DEFAULT_BRAIDED_SLOPE_REF = 0.09f;
    /** [v39] Fallback for river.braided_transition: gate smoothstep ratio bandwidth (1.5 = ~+/-50% in log space). */
    private static final float DEFAULT_BRAIDED_TRANSITION = 1.5f;
    /** [v39] Fallback for river.braided_wdr_boost: WDR gain at full gate (target braided-domain WDR 40+; the small steep streams that dominate the domain sit at law WDR ~18, so the gain is sized for them); 0 disables the pass. */
    private static final float DEFAULT_BRAIDED_WDR_BOOST = 1.2f;
    // [v41-braid-capacity 2026-12-24] braided-river Phase 2.5: the thread count is SOLVED from
    // the valley capacity equation (BRAIDED-DESIGN.md Phase 2.5), so river.braided_threads is
    // a fault fuse, not a shape knob; the belt fraction is g-weighted (lerp(min, 1, gate))
    // because the real controls (sediment supply, flow variability) are missing and the gate
    // stands in.
    /** [v41] Fallback for river.braided_threads: fault fuse (the count is solved from capacity); 0/1 = weaving off (bit-identical v39). */
    private static final int DEFAULT_BRAIDED_THREADS = 24;
    /** [v41] Fallback for river.braided_thread_sway_fraction: thread sway as a fraction of the thread pitch. */
    private static final float DEFAULT_BRAIDED_THREAD_SWAY_FRACTION = 0.35f;
    /** [v40] Fallback for river.braided_thread_wavelength_widths: thread weave wavelength in display widths. */
    private static final float DEFAULT_BRAIDED_THREAD_WAVELENGTH_WIDTHS = 6.0f;
    /** [v40] Fallback for river.braided_belt_fraction_min: g-weighted valley-belt fraction floor (max is 1). */
    private static final float DEFAULT_BRAIDED_BELT_FRACTION_MIN = 0.25f;

    static {
        loadDefaults();
        Path configPath = resolveConfigPath();
        if (configPath != null) {
            loadOverrides(configPath);
        }
    }

    private TerrainDiffusionConfig() {
    }

    /** Inference device: "cpu", "gpu", or "auto" (try GPU then fall back to CPU). */
    public static String inferenceDevice() {
        String device = readString("inference.device", "gpu");
        // On the CPU build "gpu" is meaningless (no dedicated GPU provider), so treat it as "auto":
        // tries CoreML on macOS, falls back to CPU elsewhere.
        if ("cpu".equals(BUILD_VARIANT)) {
            return "auto";
        }
        return device;
    }

    /** How the three pipeline models share the GPU. */
    public enum ModelResidency {
        /** Try to keep every model resident; fall back to swapping if the GPU cannot hold them. */
        AUTO,
        /** Keep every model resident in VRAM (fastest, needs roughly 2.5 GB). */
        RESIDENT,
        /** Only one model in VRAM at a time; reloaded on every stage switch (smallest footprint). */
        OFFLOAD
    }

    /**
     * Reads {@code inference.offload_models}: {@code auto} (default), {@code true} to always
     * offload, {@code false} to always keep models resident.
     *
     * <p>Offloading costs a full session load on every stage switch -- roughly 0.8 s per generated
     * hydrology tile, since the latent model alone is about 1 GB -- so it is worth paying only on
     * GPUs that cannot hold all three at once. {@code auto} finds that out by loading them and
     * falling back if the GPU refuses.
     */
    public static ModelResidency modelResidency() {
        String value = readString("inference.offload_models", "auto");
        return switch (value) {
            case "true" -> ModelResidency.OFFLOAD;
            case "false" -> ModelResidency.RESIDENT;
            case "auto" -> ModelResidency.AUTO;
            default -> {
                System.err.println("Invalid inference.offload_models: " + value + ", using auto");
                yield ModelResidency.AUTO;
            }
        };
    }

    /** Whether inactive models may be offloaded from VRAM between pipeline stages. */
    public static boolean offloadModels() {
        return modelResidency() != ModelResidency.RESIDENT;
    }

    /**
     * Concurrent region/tile computations. Zero selects an automatic value: 1 when models are
     * always offloaded (GPU-slot swapping already serializes every inference call, so extra
     * threads would only add queuing overhead and risk swap thrashing between different models),
     * otherwise 2.
     *
     * <p>Two is where the gain is: a region alternates between GPU inference and CPU-only river
     * and biome passes, so a second region in flight fills whichever side is idle. Beyond that the
     * two sides are both saturated and each extra region costs another ~0.6 GB of heap for its
     * full-resolution working arrays, which matters more on a server than the remaining overlap.
     */
    public static int inferenceWorkerThreads() {
        int configured = readInt("inference.worker_threads", DEFAULT_INFERENCE_WORKER_THREADS);
        if (configured == 0) {
            if (modelResidency() == ModelResidency.OFFLOAD) return 1;
            int available = Math.max(1, Runtime.getRuntime().availableProcessors());
            return available >= 4 ? 2 : 1;
        }
        if (configured < 1 || configured > MAX_INFERENCE_WORKER_THREADS) {
            System.err.println("Invalid inference.worker_threads: " + configured + ", using 1");
            return 1;
        }
        return configured;
    }

    /**
     * Decoder tiles per model call. Larger batches run faster per tile but grow peak decoder
     * VRAM by roughly 650 MiB per extra tile (256x256 inputs). 1 disables batching.
     *
     * <p>Execution providers produce slightly different floats per batch size, so this value
     * affects generated terrain bits: installs sharing a world or hydrology disk cache must
     * use the same value, and changing it can create subtle seams next to older tiles.
     */
    public static int decoderBatchSize() {
        int configured = readInt("inference.decoder_batch_size", DEFAULT_DECODER_BATCH_SIZE);
        if (configured < 1 || configured > MAX_DECODER_BATCH_SIZE) {
            System.err.println("Invalid inference.decoder_batch_size: " + configured
                    + ", using default " + DEFAULT_DECODER_BATCH_SIZE);
            return DEFAULT_DECODER_BATCH_SIZE;
        }
        return configured;
    }

    /** How far the pipeline's sliding windows overlap each other. */
    public enum WindowOverlap {
        /** Every decoder pixel is generated about twice and blended; the shipped behaviour. */
        FULL,
        /** Wider decoder stride: less duplicated inference, at some blending margin. */
        REDUCED
    }

    /**
     * Overlap between neighbouring model windows.
     *
     * <p>Each stage generates overlapping windows and blends them, which is what keeps window
     * boundaries invisible -- and also what makes the decoder generate every pixel about twice.
     * {@code reduced} widens the decoder stride (192 -> 224), with less margin for the blend to
     * hide a seam. The latent stride is not configurable: the latent stage's coarse conditioning
     * window advances in whole coarse cells per tile index, so any other latent stride would
     * slide the conditioning off the terrain it describes (see {@code WorldPipeline}).
     *
     * <p>This changes generated terrain. Treat it like {@code hydrology.tile_size}: choose it
     * before creating a world, keep it for that world's lifetime, and keep it the same across
     * installs sharing a world or a hydrology cache.
     */
    public static WindowOverlap windowOverlap() {
        String value = readString("inference.window_overlap", "full");
        return switch (value) {
            case "full" -> WindowOverlap.FULL;
            case "reduced" -> WindowOverlap.REDUCED;
            default -> {
                System.err.println("Invalid inference.window_overlap: " + value + ", using full");
                yield WindowOverlap.FULL;
            }
        };
    }

    /** TCP port for the local terrain explorer HTTP server. */
    public static int explorerPort() {
        return readInt("explorer.port", DEFAULT_EXPLORER_PORT);
    }

    /** Whether to validate SHA-256 for pre-existing local model files before use. */
    public static boolean validateModel() {
        return readBoolean("validate_model", DEFAULT_VALIDATE_MODEL);
    }

    /** Initial coarse-pixel radius for spawn land search (NxN region centered at origin). */
    public static int spawnSearchInitialSize() {
        return readInt("spawn_search.initial_size", 16);
    }

    /** Maximum coarse-pixel region size for spawn land search before giving up. */
    public static int spawnSearchMaxSize() {
        return readInt("spawn_search.max_size", 128);
    }

    /** Region side length in blocks. Must be a positive power of 2 (128, 256, 512, ...). */
    public static int tileSize() {
        int configuredTileSize = readInt("tile_size", DEFAULT_TILE_SIZE);
        if (configuredTileSize <= 0 || !isPowerOfTwo(configuredTileSize)) {
            System.err.println("Invalid tile_size: " + configuredTileSize + ", using default " + DEFAULT_TILE_SIZE);
            return DEFAULT_TILE_SIZE;
        }
        return configuredTileSize;
    }

    /** Maximum retained generated heightmap/biome regions, in bytes. */
    public static long terrainRegionCacheMaxBytes() {
        return positiveMibToBytes("terrain_cache.max_mib", DEFAULT_TERRAIN_REGION_CACHE_MAX_MIB);
    }

    /** Maximum retained generated heightmap/biome regions, by entry count. */
    public static int terrainRegionCacheMaxEntries() {
        return readPositiveInt("terrain_cache.max_entries", DEFAULT_TERRAIN_REGION_CACHE_MAX_ENTRIES);
    }

    /** Per-tensor cache limit for pipeline windows, in bytes. */
    public static long pipelineTensorCacheMaxBytes() {
        return positiveMibToBytes("pipeline_cache.tensor_max_mib", DEFAULT_PIPELINE_TENSOR_CACHE_MAX_MIB);
    }

    /** Side length of a canonical hydrology tile in output pixels/blocks. */
    public static int hydrologyTileSize() {
        int configured = readInt("hydrology.tile_size", DEFAULT_HYDROLOGY_TILE_SIZE);
        if (configured < 256 || configured > MAX_HYDROLOGY_TILE_SIZE || !isPowerOfTwo(configured)) {
            System.err.println("Invalid hydrology.tile_size: " + configured
                    + ", using default " + DEFAULT_HYDROLOGY_TILE_SIZE);
            return DEFAULT_HYDROLOGY_TILE_SIZE;
        }
        return configured;
    }

    /** Fixed analysis halo around each canonical hydrology tile. */
    public static int hydrologyAnalysisHalo() {
        int configured = readPositiveInt("hydrology.analysis_halo", DEFAULT_HYDROLOGY_ANALYSIS_HALO);
        int max = Math.max(1, hydrologyTileSize() / 2);
        if (configured > max) {
            System.err.println("Invalid hydrology.analysis_halo: " + configured
                    + ", clamping to " + max);
            return max;
        }
        return configured;
    }

    /** CPU workers used by independent hydrology passes. Zero selects all logical CPUs except one. */
    public static int hydrologyWorkerThreads() {
        int available = Math.max(1, Runtime.getRuntime().availableProcessors());
        int automatic = Math.max(1, available - 1);
        int configured = readInt("hydrology.worker_threads", DEFAULT_HYDROLOGY_WORKER_THREADS);
        if (configured == 0) return automatic;
        if (configured < 0 || configured > MAX_HYDROLOGY_WORKER_THREADS) {
            System.err.println("Invalid hydrology.worker_threads: " + configured
                    + ", using automatic value " + automatic);
            return automatic;
        }
        return Math.min(configured, available);
    }

    /** Maximum retained canonical hydrology tiles, in bytes. */
    public static long hydrologyCacheMaxBytes() {
        return positiveMibToBytes("hydrology.cache.max_mib", DEFAULT_HYDROLOGY_CACHE_MAX_MIB);
    }

    /** Maximum retained canonical hydrology tiles, by entry count. */
    public static int hydrologyCacheMaxEntries() {
        return readPositiveInt("hydrology.cache.max_entries", DEFAULT_HYDROLOGY_CACHE_MAX_ENTRIES);
    }

    /** Whether compact canonical hydrology tiles are persisted under the game cache directory. */
    public static boolean hydrologyDiskCacheEnabled() {
        return readBoolean("hydrology.disk_cache.enabled", DEFAULT_HYDROLOGY_DISK_CACHE_ENABLED);
    }

    /** Namespace used to invalidate disk tiles when custom terrain models are replaced. */
    public static String hydrologyDiskCacheNamespace() {
        return readString("hydrology.disk_cache.namespace", "default");
    }

    /** Maximum retained coarse drainage tiles, in bytes. */
    public static long coarseDrainageCacheMaxBytes() {
        return positiveMibToBytes("coarse_drainage.cache.max_mib", DEFAULT_COARSE_DRAINAGE_CACHE_MAX_MIB);
    }

    /** Maximum retained coarse drainage tiles, by entry count. */
    public static int coarseDrainageCacheMaxEntries() {
        return readPositiveInt("coarse_drainage.cache.max_entries", DEFAULT_COARSE_DRAINAGE_CACHE_MAX_ENTRIES);
    }

    /** Whether coarse drainage tiles are persisted under the game cache directory. */
    public static boolean coarseDrainageDiskCacheEnabled() {
        return readBoolean("coarse_drainage.disk_cache.enabled", DEFAULT_COARSE_DRAINAGE_DISK_CACHE_ENABLED);
    }

    /**
     * Whether coarse drainage super-tiles for neighbouring regions are built during idle time.
     *
     * <p>Entering a fresh super-tile costs one drainage pass, and without this it lands on
     * whichever chunk asks for it first. Warming runs only when no tile is being generated, so it
     * spends GPU time that would otherwise be idle. The generated terrain is the same either way.
     */
    /**
     * Whether the canonical hydrology tiles around the player are built in the background before a
     * chunk asks for them.
     *
     * <p>Building a tile takes a couple of seconds and covers 2048 blocks, so without this the
     * first chunk to cross a tile boundary stalls for that long. The work is identical whenever it
     * runs and chunk generation leaves the GPU idle most of the time, so doing it early costs
     * nothing but memory for the tiles already in the cache budget. Generated terrain is identical
     * either way.
     */
    public static boolean terrainTilePrefetchEnabled() {
        return readBoolean("terrain_prefetch.enabled", DEFAULT_TERRAIN_TILE_PREFETCH_ENABLED);
    }

    public static boolean coarseDrainagePrefetchEnabled() {
        return readBoolean("coarse_drainage.prefetch", DEFAULT_COARSE_DRAINAGE_PREFETCH_ENABLED);
    }

    /** Namespace used to invalidate disk tiles when custom terrain models are replaced. */
    public static String coarseDrainageDiskCacheNamespace() {
        return readString("coarse_drainage.disk_cache.namespace", "default");
    }

    /** Global kill switch for procedural surface structures (boulders, hoodoos, arches, ...). */
    public static boolean surfaceFeaturesEnabled() {
        return readBoolean("surface_features.enabled", DEFAULT_SURFACE_FEATURES_ENABLED);
    }

    /**
     * Whether carver altitudes are moved from the vanilla-height world they were authored for into
     * our scaled one, so that another mod's or pack's caves reach our terrain instead of stopping
     * in a band near the world floor. Turn off to run every carver exactly as it was written, which
     * leaves the terrain above roughly y=180 solid at world scales above 1.
     *
     * <p>Never has any effect at world scale 1, where the two heights are the same.</p>
     */
    public static boolean liftCarversToTerrain() {
        return readBoolean("caves.lift_carvers", DEFAULT_LIFT_CARVERS);
    }

    /**
     * Whether a carver whose altitude range was stretched also gets its per-chunk spawn chance
     * raised by the same factor, so that caves stay as frequent per vertical slab of world as the
     * author intended. Without it a tall world gets vanilla's <i>number</i> of cave systems spread
     * over several times the height, and cave entrances become correspondingly rare.
     *
     * <p>Applies only to carvers that place discrete cave systems from a spawn chance -- vanilla's
     * caves and canyons and anything reusing their configuration. Carvers that fill a whole chunk
     * from noise, such as YUNG's Better Caves, already scale with the band they are given.</p>
     */
    public static boolean caveDensityCompensation() {
        return readBoolean("caves.density_compensation", DEFAULT_CAVE_DENSITY_COMPENSATION);
    }

    /**
     * Whether the cave mod bundled with this jar (YUNG's Better Caves) generates. It is bundled
     * jar-in-jar, so a player who prefers a different cave overhaul cannot simply remove it; this
     * is how they turn it off.
     *
     * <p>Turning it off drops its carvers from every biome and puts vanilla's back, unless another
     * mod's cave carver is already there -- in which case that mod's caves are the ones that
     * generate. See {@code ScaledCarvers}.</p>
     */
    public static boolean bundledCaveModEnabled() {
        return readBoolean("caves.bundled_cave_mod", DEFAULT_BUNDLED_CAVE_MOD_ENABLED);
    }

    /**
     * Whether snow lies deeper the colder the ground is -- 1..7 layers between -3 and -7 C,
     * then a snow block plus 1..7 layers down to -12 C -- instead of vanilla's single layer
     * everywhere. Decoration only: turning it off or on changes nothing already generated.
     */
    public static boolean snowDepthScaling() {
        return readBoolean("snow.depth_scaling", DEFAULT_SNOW_DEPTH_SCALING);
    }

    /**
     * Layer cap where snow sits on a block that keeps something alive under it (a plant's block
     * entity), so a mod like Snow Real Magic can keep tending it; keep equal to that mod's
     * accumulation.maxLayers. 1..8.
     */
    public static int snowMaxLayersOverVegetation() {
        return Math.max(1, Math.min(8, readInt("snow.max_layers_over_vegetation", DEFAULT_SNOW_MAX_LAYERS_OVER_VEGETATION)));
    }

    /**
     * Whether a cave band authored to reach the surface is extended all the way to the top of
     * the world instead of stopping where its lifted top lands. Lifting keeps a band's authored
     * proportions, but the terrain does not: vanilla's caves stop at y=180 and Better Caves' at
     * y=80 in a world whose peaks sit around y=200-300, and at world scale 2 those tops land at
     * y=297 and y=97 under summits around y=400-550. With this on, every band whose authored top is
     * above sea level runs to the summit, and a spawn-chance carver's density compensation covers
     * the extra height. Bands that stay below sea level -- the deep caverns -- are never touched.
     * Changes which caves generate: pick it before creating a world and keep it.
     */
    public static boolean carversReachSummits() {
        return readBoolean("caves.reach_summits", DEFAULT_CARVERS_REACH_SUMMITS);
    }

    /**
     * Whether the bundled Better Caves carver gets an extra cavern layer in the mountains: a clone
     * of its own first cavern layer, so its caverns keep the mod's (or the pack's) tuning, with
     * the band moved from the world floor to roughly y=177 (at scale 2) up to the summit. Lowland
     * terrain never reaches the band. Does nothing without a Better Caves carver in the biome.
     * Changes which caves generate: pick it before creating a world and keep it.
     */
    public static boolean mountainCavernsEnabled() {
        return readBoolean("caves.mountain_caverns", DEFAULT_MOUNTAIN_CAVERNS);
    }

    /**
     * Share of cavern regions in the mountain layer that actually hold caverns, 0..100; Better
     * Caves' own deep layer ships at 23. Higher means larger, more connected mountain systems.
     */
    /**
     * Whether the shipped noise caves -- vanilla's cheese caverns, spaghetti tunnels, noodle
     * caves and cave entrances, cut in the density function and extended to the tall world --
     * generate. {@code auto} (the default) turns them on unless YUNG's Better Caves is present
     * and enabled, since the two together would hollow the world out; {@code true} and
     * {@code false} force it. Changes which caves generate: pick it before creating a world.
     */
    public static boolean noiseCavesEnabled() {
        String value = readString("caves.noise_caves", "auto");
        if ("true".equals(value)) return true;
        if ("false".equals(value)) return false;
        return !(bundledCaveModEnabled() && classPresent("com.yungnickyoung.minecraft.bettercaves.BetterCavesCommon"));
    }

    private static boolean classPresent(String className) {
        try {
            Class.forName(className, false, TerrainDiffusionConfig.class.getClassLoader());
            return true;
        } catch (ClassNotFoundException | LinkageError absent) {
            return false;
        }
    }

    public static float mountainCavernChancePercent() {
        return readFloatInRange("caves.mountain_caverns.chance", DEFAULT_MOUNTAIN_CAVERN_CHANCE_PERCENT, 0f, 100f);
    }

    /**
     * Whether carvers carving above scale 1 are kept from writing air or fluid near the surface, so
     * caves stay inside the terrain: no mouths on flat ground, no scars on summits, no holes
     * in the sea floor. Carvers under {@code shellExempt} in carver_altitudes.json are left
     * alone either way. No effect at world scale 1, where vanilla cave mouths belong.
     */
    public static boolean surfaceShellEnabled() {
        return readBoolean("caves.surface_shell", DEFAULT_SURFACE_SHELL);
    }

    /**
     * How many blocks below the surface the shell refuses to carve, clamped to 1..256. The
     * surface is read from the OCEAN_FLOOR heightmap, which is the ground on land and the sea
     * floor under water, so one thickness protects both.
     */
    public static int surfaceShellThickness() {
        int thickness = readPositiveInt("caves.surface_shell.thickness", DEFAULT_SURFACE_SHELL_THICKNESS);
        return Math.min(thickness, 256);
    }

    /**
     * Whether to give diffusion terrain Sengoku Jidai's ground blocks by copying its loaded
     * surface rule onto our noise settings at server load. Ignored unless that mod is installed.
     * Turn off to keep the mod's own surface rule.
     */
    public static boolean sengokuSurfaceRules() {
        return readBoolean("biome.sengoku_surface_rules", DEFAULT_SENGOKU_SURFACE_RULES);
    }

    /**
     * Fraction of the world (0..1) belonging to the Japan region, which is where catalog entries
     * gated on {@code japanRegion} -- the Sengoku Jidai biomes -- are allowed to generate. 1.0
     * puts them everywhere, 0.0 disables them entirely. Has no effect unless that mod is
     * installed. Changing it moves biome borders, so treat it like {@code tile_size}: pick a
     * value before creating a world and keep it for that world's lifetime.
     */
    public static float japanRegionShare() {
        return readUnitFloat("biome.japan_region_share", DEFAULT_JAPAN_REGION_SHARE);
    }

    /**
     * Whether warm-mountain belts are active: regions where the temperature lapse rate is eased
     * towards {@link #warmMountainLapseCPerKm()} so high terrain stays temperate or hot instead
     * of always turning cold and snowy. Inside a belt this changes biomes and, through the
     * runoff model's temperature term, river carving; nothing outside the belts moves. Like
     * {@code tile_size}, pick it before creating a world and keep it.
     */
    public static boolean warmMountainsEnabled() {
        return readBoolean("climate.warm_mountains.enabled", DEFAULT_WARM_MOUNTAINS_ENABLED);
    }

    /**
     * Lapse rate inside a warm-mountain belt, in C per km. The normal rate is about -6.5; values
     * closer to 0 keep more warmth at altitude, positive values make peaks hotter than the
     * lowlands. Values colder than the regression at a position are ignored there.
     */
    public static float warmMountainLapseCPerKm() {
        return readFloatInRange("climate.warm_mountains.lapse_c_per_km",
                DEFAULT_WARM_MOUNTAIN_LAPSE_C_PER_KM, -12f, 12f);
    }

    /**
     * Configured default terrain scale ({@code world_scale.default}), 1..6. It pre-fills the world
     * creation screen and is the scale of brand-new worlds on dedicated servers, where no creation
     * screen exists. Worlds that already carry a recorded scale ignore it. Clamped at the call
     * site by {@code WorldScaleManager}, which owns the valid range.
     */
    public static int worldScaleDefault() {
        return readInt("world_scale.default", DEFAULT_WORLD_SCALE);
    }

    /**
     * [river-redo] Configured channel width exaggeration ({@code river.width_exaggeration}),
     * 0.1..100. A pure display gain: since v22 it widens only the stamped footprint (wet disk +
     * valley influence band) and never the physics - depth, water levels and drainage shape stay
     * at the physical law's values. 1.0 = true physical widths.
     * [v22] Cache-friendly: K is part of the hydrology tile cache key (memory + disk path), so
     * changing it regenerates under a new cache entry - no manual namespace rotation needed.
     */
    public static float riverWidthExaggeration() {
        return readFloatInRange("river.width_exaggeration", DEFAULT_RIVER_WIDTH_EXAGGERATION, 0.1f, 100.0f);
    }

    /**
     * [v24] Configured channel depth exaggeration ({@code river.depth_exaggeration}),
     * 0.1..100. A pure display gain: since v24 it scales only the carved bed depth and the
     * anti-trench cap. Width stays under {@code river.width_exaggeration} (K) - the two knobs
     * are now fully independent. Physics (channelDepth, waterSurface, the level solver) stays
     * G-free per the v22 decoupling.
     * [v24] Cache-friendly: G is part of the hydrology tile cache key (memory + disk path),
     * so changing it regenerates under a new cache entry - no manual namespace rotation needed.
     */
    public static float riverDepthExaggeration() {
        return readFloatInRange("river.depth_exaggeration", DEFAULT_RIVER_DEPTH_EXAGGERATION, 0.1f, 100.0f);
    }

    /**
     * [v28] Meander wavelength in channel widths. Leopold scaling: lambda = this x W,
     * stretched by display K together with the amplitude so the wavelength-to-width ratio survives magnification.
     */
    public static float meanderWavelengthWidths() {
        return readFloatInRange("river.meander_wavelength_widths", DEFAULT_MEANDER_WAVELENGTH_WIDTHS, 2.0f, 100.0f);
    }

    /**
     * [v28] Meander amplitude in channel widths. 1.6 keeps bend radius ~2 W and sinuosity ~1.36;
     * the belt is still capped at the valley fraction, so confined rivers wind gently.
     */
    public static float meanderAmplitudeWidths() {
        return readFloatInRange("river.meander_amplitude_widths", DEFAULT_MEANDER_AMPLITUDE_WIDTHS, 0.0f, 100.0f);
    }

    /** [v28] The meander belt share of the valley floor. */
    public static float meanderValleyFraction() {
        return readFloatInRange("river.meander_valley_fraction", DEFAULT_MEANDER_VALLEY_FRACTION, 0.05f, 1.0f);
    }

    /** [v28] Wavelengths shorter than this many pixels run straight (unresolvable on the grid). */
    public static int meanderMinWavelengthPx() {
        int configured = readInt("river.meander_min_wavelength_px", DEFAULT_MEANDER_MIN_WAVELENGTH_PX);
        return Math.max(2, Math.min(100, configured));
    }

    /** [v31] Curvature second band wavelength in channel widths. */
    public static float meanderSecondWavelengthWidths() {
        return readFloatInRange("river.meander_second_wavelength_widths", DEFAULT_MEANDER_SECOND_WAVELENGTH_WIDTHS, 1.0f, 100.0f);
    }

    /** [v31] Curvature second band amplitude in channel widths. */
    public static float meanderSecondAmplitudeWidths() {
        return readFloatInRange("river.meander_second_amplitude_widths", DEFAULT_MEANDER_SECOND_AMPLITUDE_WIDTHS, 0.0f, 100.0f);
    }

    /** [v31] Along-reach width modulation amplitude (fraction of the law width). */
    public static float riverWidthModulationFraction() {
        return readFloatInRange("river.width_modulation_fraction", DEFAULT_RIVER_WIDTH_MODULATION_FRACTION, 0.0f, 1.0f);
    }

    /** [v31] Along-reach width modulation wavelength in channel widths. */
    public static float riverWidthModulationWavelengthWidths() {
        return readFloatInRange("river.width_modulation_wavelength_widths", DEFAULT_RIVER_WIDTH_MODULATION_WAVELENGTH_WIDTHS, 1.0f, 100.0f);
    }

    /** [v32] Tributary confluence reshape: oblique entry angle in degrees; 0 disables the pass (v31 stamping). */
    public static float riverTributaryMergeAngleDeg() {
        return readFloatInRange("river.tributary_merge_angle_deg",
                DEFAULT_TRIBUTARY_MERGE_ANGLE_DEG, 0.0f, 89.0f);
    }

    /** [v37-pond-breach] Pond breach threshold in metres: a pond surface more than this above the lowest river surface stamped over it drains to that level. 0 disables the pass. */
    public static float riverPondBreachThresholdM() {
        return readFloatInRange("river.pond_breach_threshold_m",
                DEFAULT_RIVER_POND_BREACH_THRESHOLD_M, 0.0f, 1_000.0f);
    }
    /** [v37-depth-reach-smooth] Along-chain depth smoothing half-window in display footprints; 0 disables the pass (bit-equal v36). */
    public static float riverDepthReachSmoothWidths() {
        return readFloatInRange("river.depth_reach_smooth_widths",
                DEFAULT_RIVER_DEPTH_REACH_SMOOTH_WIDTHS, 0.0f, 100.0f);
    }
    public static float riverReachSlopeBaselineM() {
        return readFloatInRange("river.reach_slope_baseline_m",
                DEFAULT_RIVER_REACH_SLOPE_BASELINE_M, 50.0f, 100_000.0f);
    }
    /** [v34] Centreline spline cutoff window in display footprints; 0 disables the pass (bit-equal v33 fallback). */
    public static float riverCenterlineSplineCutoffWidths() {
        return readFloatInRange("river.centerline_spline_cutoff_widths",
                DEFAULT_RIVER_CENTERLINE_SPLINE_CUTOFF_WIDTHS, 0.0f, 12.0f);
    }

    /** [v31] Cut (outer) bank radius modulation amplitude (fraction of display radius). */
    public static float bankOuterFraction() {
        return readFloatInRange("river.bank_outer_fraction", DEFAULT_BANK_OUTER_FRACTION, 0.0f, 0.5f);
    }

    /** [v31] Cut (outer) bank modulation wavelength in channel widths. */
    public static float bankOuterWavelengthWidths() {
        return readFloatInRange("river.bank_outer_wavelength_widths", DEFAULT_BANK_OUTER_WAVELENGTH_WIDTHS, 1.0f, 100.0f);
    }

    /** [v31] Point-bar (inner) bank radius modulation amplitude (fraction of display radius). */
    public static float bankInnerFraction() {
        return readFloatInRange("river.bank_inner_fraction", DEFAULT_BANK_INNER_FRACTION, 0.0f, 0.5f);
    }

    /** [v31] Point-bar (inner) bank modulation wavelength in channel widths. */
    public static float bankInnerWavelengthWidths() {
        return readFloatInRange("river.bank_inner_wavelength_widths", DEFAULT_BANK_INNER_WAVELENGTH_WIDTHS, 1.0f, 100.0f);
    }

    /** [v38-steep-straight] Master switch of the steep-slope de-meandering gate. */
    public static boolean meanderGateEnabled() {
        return readBoolean("river.meander_gate_enabled", DEFAULT_MEANDER_GATE_ENABLED);
    }

    /** [v38] Axis value below which the gate stays 1 (full meander). */
    public static float meanderGateSlopeLow() {
        return readFloatInRange("river.meander_gate_slope_low", DEFAULT_MEANDER_GATE_SLOPE_LOW, 0.0f, 1.0f);
    }

    /** [v38] Axis value above which the gate is 0 (straight reach). */
    public static float meanderGateSlopeHigh() {
        return readFloatInRange("river.meander_gate_slope_high", DEFAULT_MEANDER_GATE_SLOPE_HIGH, 0.0f, 1.0f);
    }

    /** [v38] Accumulation exponent of the gate axis; 0 = pure slope discriminator. */
    public static float meanderGateFlowExp() {
        return readFloatInRange("river.meander_gate_flow_exp", DEFAULT_MEANDER_GATE_FLOW_EXP, 0.0f, 1.0f);
    }

    // [v39-braided-wdr] braided-state keys; the exponent is NOT duplicated - it shares
    // river.meander_gate_flow_exp with the v38 meander gate (one discriminator axis, one key).
    /** [v39] Braided discriminator constant C; 0 = pass off (bit-identical v38). */
    public static float braidedSlopeRef() {
        return readFloatInRange("river.braided_slope_ref", DEFAULT_BRAIDED_SLOPE_REF, 0.0f, 1.0f);
    }

    /** [v39] Gate smoothstep ratio bandwidth; > 1. */
    public static float braidedTransition() {
        return readFloatInRange("river.braided_transition", DEFAULT_BRAIDED_TRANSITION, 1.0f, 100.0f);
    }

    /** [v39] WDR gain at full braided gate; 0 = pass off (bit-identical v38). */
    public static float braidedWdrBoost() {
        return readFloatInRange("river.braided_wdr_boost", DEFAULT_BRAIDED_WDR_BOOST, 0.0f, 100.0f);
}

    // [v41-braid-capacity] weaving keys; threads is a FAULT FUSE - N is solved from the valley
    // capacity equation (Phase 2.5, BRAIDED-DESIGN.md), normal terrain never reaches the fuse.
    /** [v41] Thread-count fault fuse; 0/1 = weaving off (bit-identical v39). */
    public static int braidedThreads() {
        int configured = readInt("river.braided_threads", DEFAULT_BRAIDED_THREADS);
        return Math.max(0, Math.min(64, configured)); // hard cap 64: fault bound on stamp cost only
    }

    /** [v41] Thread sway as a fraction of the thread pitch; 0 = straight slot threads, 0.5 = ceiling before neighbours cross. */
    public static float braidedThreadSwayFraction() {
        return readFloatInRange("river.braided_thread_sway_fraction", DEFAULT_BRAIDED_THREAD_SWAY_FRACTION, 0.0f, 0.5f);
    }

    /** [v40] Thread weave wavelength, display widths; >= 1. */
    public static float braidedThreadWavelengthWidths() {
        return readFloatInRange("river.braided_thread_wavelength_widths", DEFAULT_BRAIDED_THREAD_WAVELENGTH_WIDTHS, 1.0f, 1000.0f);
    }

    /** [v40] g-weighted valley-belt fraction floor; the live fraction lerps from this to 1 with the gate. */
    public static float braidedBeltFractionMin() {
        return readFloatInRange("river.braided_belt_fraction_min", DEFAULT_BRAIDED_BELT_FRACTION_MIN, 0.0f, 1.0f);
    }
    private static void loadDefaults() {
        boolean loadedFromResource = false;
        try (InputStream in = TerrainDiffusionConfig.class.getResourceAsStream(RESOURCE_PATH)) {
            if (in != null) {
                PROPERTIES.load(in);
                loadedFromResource = true;
            }
        } catch (IOException e) {
            System.err.println("Failed to load default config from resource: " + e.getMessage());
        }

        if (!loadedFromResource) {
            PROPERTIES.setProperty("inference.device", "gpu");
            PROPERTIES.setProperty("validate_model", String.valueOf(DEFAULT_VALIDATE_MODEL));
            PROPERTIES.setProperty("tile_size", String.valueOf(DEFAULT_TILE_SIZE));
            PROPERTIES.setProperty("terrain_cache.max_mib", String.valueOf(DEFAULT_TERRAIN_REGION_CACHE_MAX_MIB));
            PROPERTIES.setProperty("terrain_cache.max_entries", String.valueOf(DEFAULT_TERRAIN_REGION_CACHE_MAX_ENTRIES));
            PROPERTIES.setProperty("pipeline_cache.tensor_max_mib", String.valueOf(DEFAULT_PIPELINE_TENSOR_CACHE_MAX_MIB));
            PROPERTIES.setProperty("hydrology.tile_size", String.valueOf(DEFAULT_HYDROLOGY_TILE_SIZE));
            PROPERTIES.setProperty("hydrology.analysis_halo", String.valueOf(DEFAULT_HYDROLOGY_ANALYSIS_HALO));
            PROPERTIES.setProperty("hydrology.worker_threads", String.valueOf(DEFAULT_HYDROLOGY_WORKER_THREADS));
            PROPERTIES.setProperty("hydrology.cache.max_mib", String.valueOf(DEFAULT_HYDROLOGY_CACHE_MAX_MIB));
            PROPERTIES.setProperty("hydrology.cache.max_entries", String.valueOf(DEFAULT_HYDROLOGY_CACHE_MAX_ENTRIES));
            PROPERTIES.setProperty("hydrology.disk_cache.enabled", String.valueOf(DEFAULT_HYDROLOGY_DISK_CACHE_ENABLED));
            PROPERTIES.setProperty("hydrology.disk_cache.namespace", "default");
            PROPERTIES.setProperty("coarse_drainage.cache.max_mib", String.valueOf(DEFAULT_COARSE_DRAINAGE_CACHE_MAX_MIB));
            PROPERTIES.setProperty("coarse_drainage.cache.max_entries", String.valueOf(DEFAULT_COARSE_DRAINAGE_CACHE_MAX_ENTRIES));
            PROPERTIES.setProperty("coarse_drainage.disk_cache.enabled", String.valueOf(DEFAULT_COARSE_DRAINAGE_DISK_CACHE_ENABLED));
            PROPERTIES.setProperty("coarse_drainage.disk_cache.namespace", "default");
            PROPERTIES.setProperty("coarse_drainage.prefetch", String.valueOf(DEFAULT_COARSE_DRAINAGE_PREFETCH_ENABLED));
            PROPERTIES.setProperty("surface_features.enabled", String.valueOf(DEFAULT_SURFACE_FEATURES_ENABLED));
            PROPERTIES.setProperty("biome.japan_region_share", String.valueOf(DEFAULT_JAPAN_REGION_SHARE));
            PROPERTIES.setProperty("biome.sengoku_surface_rules", String.valueOf(DEFAULT_SENGOKU_SURFACE_RULES));
        }
    }

    private static String readString(String key, String defaultValue) {
        String value = PROPERTIES.getProperty(key);
        return value != null ? value.trim().toLowerCase() : defaultValue;
    }

    private static Path resolveConfigPath() {
        try {
            // [D4] 配置住进 config/terrain-diffusion-mc/ 子目录, 与 carver_altitudes.json 同居;
            // 旧版 (2.3.0 及之前) 文件躺在 config 根, 首次启动一次性搬入, 已调好的值不丢。
            Path dir = PlatformPaths.configDir().resolve(CONFIG_DIR);
            Path file = dir.resolve(FILE_NAME);
            Path legacy = PlatformPaths.configDir().resolve(FILE_NAME);
            if (!Files.exists(file)) {
                Directories.createIfAbsent(dir);
                if (Files.exists(legacy)) {
                    try {
                        Files.move(legacy, file);
                    } catch (IOException e) {
                        // 搬不动就留着: 新路径照常播种, 旧文件原样保留, 已调值可手动找回
                        System.err.println("Legacy config migration failed: " + e.getMessage());
                    }
                }
            }
            return file;
        } catch (RuntimeException | IOException e) {
            System.err.println("Config directory unavailable or legacy migration failed: " + e.getMessage());
            return null;
        }
    }

    private static void loadOverrides(Path configPath) {
        try {
            Directories.createIfAbsent(configPath.getParent());
            if (Files.exists(configPath)) {
                try (InputStream in = Files.newInputStream(configPath)) {
                    Properties overrides = new Properties();
                    overrides.load(in);
                    PROPERTIES.putAll(overrides);
                }
                // [v24-config-backfill] Append missing keys to the file so users can
                // discover new knobs added after their config was seeded [长期记忆: 108]
                backfillMissingKeys(configPath);
            } else {
                writeConfig(configPath);
            }
        } catch (IOException e) {
            System.err.println("Failed to read config file: " + e.getMessage());
        }
    }

    /**
     * [v24-config-backfill] Appends template keys that the user's config file is missing,
     * preserving their surrounding comment blocks. User-edited content is never touched;
     * only the missing blocks are appended to the file's tail [长期记忆: 108].
     */
    private static void backfillMissingKeys(Path configPath) {
        try {
            // Load the template's lines and the user's existing key set
            java.util.List<String> templateLines = new java.util.ArrayList<>();
            try (InputStream in = TerrainDiffusionConfig.class.getResourceAsStream(RESOURCE_PATH);
                 java.io.BufferedReader reader = new java.io.BufferedReader(
                         new java.io.InputStreamReader(in, java.nio.charset.StandardCharsets.UTF_8))) {
                String line;
                while ((line = reader.readLine()) != null) templateLines.add(line);
            }
            java.util.Set<String> existingKeys = new java.util.HashSet<>();
            try (InputStream in = Files.newInputStream(configPath)) {
                Properties existing = new Properties();
                existing.load(in);
                existingKeys.addAll(existing.stringPropertyNames());
            }
            // Walk the template, grouping comment lines and key lines into blocks
            java.util.List<String> toAppend = new java.util.ArrayList<>();
            java.util.List<String> pending = new java.util.ArrayList<>();
            for (String line : templateLines) {
                String trimmed = line.trim();
                if (trimmed.startsWith("#") || trimmed.isEmpty()) {
                    pending.add(line);
                } else if (trimmed.contains("=")) {
                    String key = trimmed.substring(0, trimmed.indexOf('=')).trim();
                    if (!existingKeys.contains(key)) {
                        toAppend.addAll(pending);
                        toAppend.add(line);
                    }
                    pending.clear();
                } else {
                    pending.add(line);
                }
            }
            if (!toAppend.isEmpty()) {
                // Append a separator and the missing blocks to the file's tail
                java.util.List<String> output = new java.util.ArrayList<>();
                output.add("");
                output.add("# === Keys added after this file was seeded (config backfill) ===");
                output.addAll(toAppend);
                Files.write(configPath, (String.join(System.lineSeparator(), output) + System.lineSeparator())
                        .getBytes(java.nio.charset.StandardCharsets.UTF_8),
                        java.nio.file.StandardOpenOption.APPEND);
                System.out.println("[terrain-diffusion] Config backfill: appended "
                        + toAppend.stream().filter(l -> l.contains("=") && !l.trim().startsWith("#")).count()
                        + " new key(s) to " + configPath);
            }
        } catch (Exception e) {
            System.err.println("Config backfill failed (non-fatal): " + e.getMessage());
        }
    }

    private static void writeConfig(Path configPath) {
        try (InputStream defaultConfigInputStream = TerrainDiffusionConfig.class.getResourceAsStream(RESOURCE_PATH)) {
            if (defaultConfigInputStream != null) {
                Files.copy(defaultConfigInputStream, configPath);
                return;
            }
            System.err.println("Default config resource not found: " + RESOURCE_PATH);
        } catch (IOException e) {
            System.err.println("Failed to copy default config resource: " + e.getMessage());
        }
    }

    private static boolean readBoolean(String key, boolean defaultValue) {
        String value = PROPERTIES.getProperty(key);
        return value != null ? Boolean.parseBoolean(value.trim()) : defaultValue;
    }

    private static int readInt(String key, int defaultValue) {
        String value = PROPERTIES.getProperty(key);
        if (value == null) return defaultValue;
        try {
            return Integer.parseInt(value);
        } catch (NumberFormatException e) {
            System.err.println("Invalid int for " + key + ": " + value + ", using default " + defaultValue);
            return defaultValue;
        }
    }

    private static float readFloatInRange(String key, float defaultValue, float min, float max) {
        String value = PROPERTIES.getProperty(key);
        if (value == null) return defaultValue;
        try {
            float parsed = Float.parseFloat(value.trim());
            if (parsed < min || parsed > max || Float.isNaN(parsed)) {
                System.err.println("Out-of-range value for " + key + ": " + value
                        + " (expected " + min + ".." + max + "), using default " + defaultValue);
                return defaultValue;
            }
            return parsed;
        } catch (NumberFormatException e) {
            System.err.println("Invalid float for " + key + ": " + value + ", using default " + defaultValue);
            return defaultValue;
        }
    }

    private static float readUnitFloat(String key, float defaultValue) {
        String value = PROPERTIES.getProperty(key);
        if (value == null) return defaultValue;
        try {
            float parsed = Float.parseFloat(value.trim());
            if (parsed < 0f || parsed > 1f || Float.isNaN(parsed)) {
                System.err.println("Out-of-range value for " + key + ": " + value
                        + " (expected 0..1), using default " + defaultValue);
                return defaultValue;
            }
            return parsed;
        } catch (NumberFormatException e) {
            System.err.println("Invalid float for " + key + ": " + value + ", using default " + defaultValue);
            return defaultValue;
        }
    }

    private static int readPositiveInt(String key, int defaultValue) {
        int value = readInt(key, defaultValue);
        if (value <= 0) {
            System.err.println("Invalid positive int for " + key + ": " + value + ", using default " + defaultValue);
            return defaultValue;
        }
        return value;
    }

    private static long positiveMibToBytes(String key, int defaultMib) {
        int mib = readPositiveInt(key, defaultMib);
        return (long) mib * 1024L * 1024L;
    }

    private static boolean isPowerOfTwo(int value) {
        return (value & (value - 1)) == 0;
    }

    private static String readBuildVariant() {
        try (InputStream in = TerrainDiffusionConfig.class.getResourceAsStream("/build-variant.properties")) {
            if (in == null) return "unknown";
            Properties props = new Properties();
            props.load(in);
            return props.getProperty("build.variant", "unknown");
        } catch (IOException e) {
            return "unknown";
        }
    }

}
