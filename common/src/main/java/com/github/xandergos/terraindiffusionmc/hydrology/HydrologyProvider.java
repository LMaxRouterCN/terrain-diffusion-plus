package com.github.xandergos.terraindiffusionmc.hydrology;

import com.github.xandergos.terraindiffusionmc.config.TerrainDiffusionConfig;
import com.github.xandergos.terraindiffusionmc.platform.PlatformPaths;
import com.github.xandergos.terraindiffusionmc.platform.Directories;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.EOFException;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Canonical, world-coordinate hydrology tiles shared by the explorer and Minecraft terrain generation.
 *
 * <p>The visible/requested region is never used as a drainage domain. Every coordinate belongs to one fixed
 * hydrology tile. Tiles are compacted after generation and retained as int16 elevation, int16 biome, uint8 water
 * strength, and int16 water surface. The same compact representation is persisted to disk.</p>
 */
public final class HydrologyProvider {
    private static final Logger LOG = LoggerFactory.getLogger(HydrologyProvider.class);

    /** Increment when generated hydrology or compact encoding becomes semantically incompatible. */
    private static final int ALGORITHM_VERSION = 42; // [v42-determinism 2026-12-24] stampChannelPoint fast-path skip extended to the four section-independent merges (waterSurface max / riverSurfaceMin min / channelRadius + channelDepth max) - fixes the workers>1 checksum drift and a deterministic surface loss at workers=1; geometry changes on overlapping stamps, old tiles regenerate. // [v41-braid-capacity 2026-12-24] capacity-equation thread count + slot geometry replace the v40 estimate+clamp (BRAIDED-DESIGN.md Phase 2.5); geometry changes, old tiles regenerate. // [v40-braided-weave 2026-12-24] thread weaving joins the cache identity (four weave config keys; the gate/budget fields are derived per window, not identity) // [v39-braided-wdr 2026-12-23] braided-state WDR gate joins the cache identity // [v38-steep-straight 2026-12-23] steep-slope de-meander gate fades both meander bands on steep small reaches; identical inputs give different geometry, so per the v23 errata rule the version bumps and old tiles regenerate. // [v37-carve-merge 2026-12-22] lake/river carve min-merge + pond breach drainage + along-chain depth smoothing change the tile payload; per the v23 errata rule the version bumps and old tiles regenerate. [v36-bank-stability 2026-12-18] the WDR bank-stability floor (FluvialRiverNetwork.WDR_BANK_FLOOR) changes depth on flat reaches; per the v23 errata rule the version bumps and old tiles regenerate. // [v35-profile-first 2026-12-18] reach-baseline slope + two-pass profile (the v33 smoothing pass removed) joins the cache identity; identical inputs give different geometry, so per the v23 errata rule the version bumps and old tiles regenerate. // [v34-centerline-spline 2026-12-17] centreline spline joins the cache identity; identical inputs give different geometry, so per the v23 errata rule the version bumps and old tiles regenerate. // [v33-tangent-smooth 2026-12-16] tangent field smoothing joins the cache identity; identical inputs give different geometry, so per the v23 errata rule the version bumps and old tiles regenerate. // [v31-three-freedom 2026-12-12] curvature 2nd band + width modulation + bank asymmetry join the cache identity // [v29-display-climb 2026-12-11] the meander climb gate MEANDER_CLIMB_M scales by river.width_exaggeration K at its use site, moving the gate into display space together with the amplitude it bounds; the physical-only 3 m gate had cut every display river back to the valley floor (the v26-v28 "no visible effect" root cause); K=1 is bit-identical, K>1 changes geometry, so per the v23 errata rule the version bumps and old tiles regenerate. [v28-meander-spectrum 2026-12-11] meander law rebuilt: wavelength lambda = 11 W (Leopold scaling), amplitude A = min(1.6 W, 0.42 valley), noise bands retired; identical inputs give different geometry, so per the v23 errata rule the version bumps and old tiles regenerate. [v27-meander-order 2026-12-11] meander cap order swapped: the valley cap now constrains the physical belt before K magnifies it (v26 capped the stretched amplitude, so at K >> 1 every river ran at 42% of valley width); identical inputs give different geometry, so per the v23 errata rule the version bumps and old tiles regenerate. [v26-meander-k 2026-12-11] meander amplitude now scales with display K (meandering is display geometry, K=1 identity); identical inputs give different geometry, so per the v23 errata rule the version bumps and old hydrology tiles regenerate. [v25-slope-source 2026-12-10] depth-chain slope source moved from the filled surface to the smoothed natural face (channelDepths reads valleyReference now); depth values change for identical inputs, so per the v23 errata rule (depth behaviour change must change cache identity) the version bumps and old hydrology tiles regenerate. [长期记忆: 111] [v24-depth-split 2026-12-10] K/G split: depth now scales with river.depth_exaggeration G (independent of width K); TileKey/disk header/disk path carry G too. [v23-depth-gain 2026-12-10] carve depth scaled with display K (superseded by v24 split). [v22-display-k 2026-12-09] display K decoupled from physics: width_exaggeration moved from radiusPixels to the stamping footprint; WDR slope exponent 0.5->0.3 (Manning); TileKey + disk path carry K so caches switch automatically (supersedes v21-throughflow) | [v30-tri-knife 2026-12-11] centreline clamp 0.48->2.5 px + water-level merge + wet-mask depth gate land together; geometry changes, old tiles regenerate.
    private static final int DISK_FORMAT_VERSION = 15; // [v40-braided-weave] identity block grows by one braided-threads int + three weave floats // [v39-braided-wdr] identity block grows by three braided floats // [v38] meander gate identity block grows by one boolean + three floats // [v37] two floats appended to the tile header: pondBreachThresholdM + depthReachSmoothWidths [v35] the ts float slot becomes the reach-slope-baseline rb float // [v34] identity block grows by the centreline-spline ccs float // [v33] identity block grows by the tangent-smoothing ts float // [v31] identity block grows by 8 three-freedom floats // [v30] waterSurface array now stores eighths of a model metre (x8, 0.125 m) instead of whole metres, so max-merged level steps survive the round trip; [v28] four meander fields appended to the tile header (after depthExaggeration); [v24] G field added to the tile header (after widthExaggeration); [v22] K field added (after tileJ)
    private static final int DISK_MAGIC = 0x54444859; // TDHY
    /** Keeps the initial explorer viewport centered on a canonical grid boundary-compatible origin. */
    public static final int GRID_ORIGIN = -512;
    private static final int IO_BUFFER_SIZE = 4 * 1024 * 1024;

    private static final ExecutorService DISK_WRITER = Executors.newSingleThreadExecutor(r -> {
        Thread thread = new Thread(r, "terrain-diffusion-hydrology-cache-writer");
        thread.setDaemon(true);
        return thread;
    });
    private static final Set<Path> PENDING_DISK_WRITES = ConcurrentHashMap.newKeySet();

    @FunctionalInterface
    public interface TileGenerator {
        HydrologyTile generate(int coreI0, int coreJ0, int coreSize, int halo, int scale, boolean blockLowAltitudeSources);
    }

    private record TileKey(long seed, int scale, boolean blockLowAltitudeSources, int tileI, int tileJ, int algorithmVersion, float widthExaggeration, float depthExaggeration, float meanderWavelengthWidths, float meanderAmplitudeWidths, float meanderValleyFraction, int meanderMinWavelengthPx, float meanderSecondWavelengthWidths, float meanderSecondAmplitudeWidths, float widthModulationFraction, float widthModulationLambdaWidths, float bankOuterFraction, float bankOuterLambdaWidths, float bankInnerFraction, float bankInnerLambdaWidths, float reachSlopeBaselineM, float centerlineSplineCutoffWidths, float pondBreachThresholdM, float depthReachSmoothWidths, boolean meanderGateEnabled, float meanderGateSlopeLow, float meanderGateSlopeHigh, float meanderGateFlowExp, float braidedSlopeRef, float braidedTransition, float braidedWdrBoost, int braidedThreads, float braidedThreadSwayFraction, float braidedThreadWavelengthWidths, float braidedBeltFractionMin) {} // [v38] gate + [v22] K + [v24] G + [v28] meander law + [v34] ccs + [v35] rb (replacing the v33 ts) fields are part of the cache identity

    private final TileGenerator generator;
    private final int tileSize;
    private final int halo;
    private final int maxEntries;
    private final long maxBytes;
    private final boolean diskCacheEnabled;
    private final Path diskCacheRoot;

    /** Access-ordered map, guarded by this instance. */
    private final LinkedHashMap<TileKey, HydrologyTile> cache = new LinkedHashMap<>(16, 0.75f, true);
    private long retainedBytes;

    /**
     * Per-tile-key locks so two threads racing to generate the *same* missing tile (e.g. an
     * explorer request and a chunk-gen request landing on the same tile at once) don't do the
     * work twice. Deliberately not a single global lock: {@link HydrologyParallel}'s pool
     * already handles concurrent {@code invoke()} calls from multiple external threads fine
     * (callers park rather than spin), and serializing across *different* tiles would make
     * latency-sensitive explorer requests queue behind unrelated, possibly large, background
     * world-gen tile generations.
     */
    private final ConcurrentHashMap<TileKey, Object> generationLocks = new ConcurrentHashMap<>();

    public HydrologyProvider(TileGenerator generator) {
        this.generator = generator;
        this.tileSize = TerrainDiffusionConfig.hydrologyTileSize();
        this.halo = TerrainDiffusionConfig.hydrologyAnalysisHalo();
        this.maxEntries = TerrainDiffusionConfig.hydrologyCacheMaxEntries();
        this.maxBytes = TerrainDiffusionConfig.hydrologyCacheMaxBytes();
        this.diskCacheEnabled = TerrainDiffusionConfig.hydrologyDiskCacheEnabled();
        String cacheNamespace = sanitizeNamespace(TerrainDiffusionConfig.hydrologyDiskCacheNamespace());
        this.diskCacheRoot = PlatformPaths.gameDir()
                .resolve("terrain-diffusion-cache")
                .resolve("hydrology")
                .resolve(cacheNamespace)
                .resolve("v" + ALGORITHM_VERSION)
                .resolve("tile-" + tileSize + "-halo-" + halo);
    }

    /**
     * Assemble all compact data required by Minecraft terrain generation.
     * Coordinates use i=Z/row and j=X/column and end coordinates are exclusive.
     */
    public HydrologyRegion getRegion(long seed, int i1, int j1, int i2, int j2, int scale,
                                     boolean blockLowAltitudeSources, boolean withBiomes) {
        return assembleRegion(seed, i1, j1, i2, j2, scale, blockLowAltitudeSources, withBiomes, false);
    }

    /**
     * Same as {@link #getRegion}, but returns {@code null} instead of generating (or reading from
     * disk) when any canonical tile the region needs is not already resident in the memory cache.
     *
     * <p>This exists so a chunk-generation worker can assemble a region from tiles that are
     * already there without queueing behind an unrelated multi-second tile build. The values are a
     * pure copy out of the same canonical tiles the generating path would use, so a region
     * assembled this way is byte-for-byte what {@link #getRegion} would have returned.</p>
     */
    public HydrologyRegion getRegionIfResident(long seed, int i1, int j1, int i2, int j2, int scale,
                                               boolean blockLowAltitudeSources, boolean withBiomes) {
        return assembleRegion(seed, i1, j1, i2, j2, scale, blockLowAltitudeSources, withBiomes, true);
    }

    /** True when every canonical tile covering the region is already in the memory cache. */
    public boolean isRegionResident(long seed, int i1, int j1, int i2, int j2, int scale,
                                    boolean blockLowAltitudeSources) {
        int firstTileI = tileIndex(i1);
        int lastTileI = tileIndex(i2 - 1);
        int firstTileJ = tileIndex(j1);
        int lastTileJ = tileIndex(j2 - 1);
        for (int tileI = firstTileI; tileI <= lastTileI; tileI++) {
            for (int tileJ = firstTileJ; tileJ <= lastTileJ; tileJ++) {
                if (residentTile(seed, scale, blockLowAltitudeSources, tileI, tileJ) == null) return false;
            }
        }
        return true;
    }

    private HydrologyRegion assembleRegion(long seed, int i1, int j1, int i2, int j2, int scale,
                                           boolean blockLowAltitudeSources, boolean withBiomes,
                                           boolean residentOnly) {
        RegionShape shape = validateRegion(i1, j1, i2, j2, scale);
        if (residentOnly && !isRegionResident(seed, i1, j1, i2, j2, scale, blockLowAltitudeSources)) {
            return null;
        }
        short[] elevation = new short[shape.cells];
        byte[] waterMask = new byte[shape.cells];
        short[] waterSurface = new short[shape.cells];
        short[] biomeIndexes = withBiomes ? new short[shape.cells] : null;
        byte[] snowLayers = new byte[shape.cells];

        if (!copyTiles(seed, scale, blockLowAltitudeSources, i1, j1, i2, j2, shape.width,
                elevation, waterMask, waterSurface, biomeIndexes, snowLayers, residentOnly)) {
            return null;
        }
        return new HydrologyRegion(elevation, waterMask, waterSurface, biomeIndexes, snowLayers, shape.height, shape.width);
    }

    /** One line for {@code /td-status}: tiles in memory, their size, and the disk cache state. */
    public synchronized String statusLine() {
        return String.format("%d of up to %d (%d MiB of %d MiB), tile %d blocks, disk cache %s",
                cache.size(), maxEntries, retainedBytes >> 20, maxBytes >> 20, tileSize,
                diskCacheEnabled ? "on" : "off");
    }

    /** Clears only the memory cache. Persisted canonical tiles intentionally survive restarts and seed changes. */
    public synchronized void clear() {
        cache.clear();
        retainedBytes = 0L;
    }

    public int tileSize() {
        return tileSize;
    }

    /** Canonical tile index containing a block coordinate, on the fixed world grid. */
    public int tileIndexForBlock(int coordinate) {
        return tileIndex(coordinate);
    }

    /** First block coordinate of a canonical tile index, on the fixed world grid. */
    public int tileOriginForIndex(int index) {
        return tileOrigin(index);
    }

    /** True when this canonical tile is already in the memory cache. */
    public boolean isTileResident(long seed, int scale, boolean blockLowAltitudeSources,
                                  int tileI, int tileJ) {
        return residentTile(seed, scale, blockLowAltitudeSources, tileI, tileJ) != null;
    }

    /**
     * Generates and caches one canonical tile if it is not already available, and returns whether
     * it is now resident. Used by background warming; identical in effect to the first foreground
     * request that would otherwise have had to build it, and deduplicated against that request
     * through the same per-key generation lock.
     */
    public boolean ensureTile(long seed, int scale, boolean blockLowAltitudeSources,
                              int tileI, int tileJ) {
        return getTile(seed, scale, blockLowAltitudeSources, tileI, tileJ) != null;
    }

    public int analysisHalo() {
        return halo;
    }

    private RegionShape validateRegion(int i1, int j1, int i2, int j2, int scale) {
        if (i2 <= i1 || j2 <= j1) {
            throw new IllegalArgumentException("Hydrology region must have positive dimensions");
        }
        if (scale <= 0) {
            throw new IllegalArgumentException("Hydrology scale must be positive");
        }
        int height = i2 - i1;
        int width = j2 - j1;
        return new RegionShape(height, width, Math.multiplyExact(height, width));
    }

    private boolean copyTiles(long seed, int scale, boolean blockLowAltitudeSources,
                              int i1, int j1, int i2, int j2, int requestWidth,
                              short[] elevation, byte[] waterMask, short[] waterSurface, short[] biomeIndexes,
                              byte[] snowLayers, boolean residentOnly) {
        int firstTileI = tileIndex(i1);
        int lastTileI = tileIndex(i2 - 1);
        int firstTileJ = tileIndex(j1);
        int lastTileJ = tileIndex(j2 - 1);

        for (int tileI = firstTileI; tileI <= lastTileI; tileI++) {
            for (int tileJ = firstTileJ; tileJ <= lastTileJ; tileJ++) {
                HydrologyTile tile = residentOnly
                        ? residentTile(seed, scale, blockLowAltitudeSources, tileI, tileJ)
                        : getTile(seed, scale, blockLowAltitudeSources, tileI, tileJ);
                if (tile == null) return false;
                copyIntersection(tile, i1, j1, i2, j2, requestWidth,
                        elevation, waterMask, waterSurface, biomeIndexes, snowLayers);
            }
        }
        return true;
    }

    /** Memory-cache probe only: never generates and never touches the disk cache. */
    private HydrologyTile residentTile(long seed, int scale, boolean blockLowAltitudeSources,
                                       int tileI, int tileJ) {
        TileKey key = new TileKey(seed, scale, blockLowAltitudeSources, tileI, tileJ, ALGORITHM_VERSION, TerrainDiffusionConfig.riverWidthExaggeration(), TerrainDiffusionConfig.riverDepthExaggeration(), TerrainDiffusionConfig.meanderWavelengthWidths(), TerrainDiffusionConfig.meanderAmplitudeWidths(), TerrainDiffusionConfig.meanderValleyFraction(), TerrainDiffusionConfig.meanderMinWavelengthPx(), TerrainDiffusionConfig.meanderSecondWavelengthWidths(), TerrainDiffusionConfig.meanderSecondAmplitudeWidths(), TerrainDiffusionConfig.riverWidthModulationFraction(), TerrainDiffusionConfig.riverWidthModulationWavelengthWidths(), TerrainDiffusionConfig.bankOuterFraction(), TerrainDiffusionConfig.bankOuterWavelengthWidths(), TerrainDiffusionConfig.bankInnerFraction(), TerrainDiffusionConfig.bankInnerWavelengthWidths(), TerrainDiffusionConfig.riverReachSlopeBaselineM(), TerrainDiffusionConfig.riverCenterlineSplineCutoffWidths(), TerrainDiffusionConfig.riverPondBreachThresholdM(), TerrainDiffusionConfig.riverDepthReachSmoothWidths(), TerrainDiffusionConfig.meanderGateEnabled(), TerrainDiffusionConfig.meanderGateSlopeLow(), TerrainDiffusionConfig.meanderGateSlopeHigh(), TerrainDiffusionConfig.meanderGateFlowExp(), TerrainDiffusionConfig.braidedSlopeRef(), TerrainDiffusionConfig.braidedTransition(), TerrainDiffusionConfig.braidedWdrBoost(), TerrainDiffusionConfig.braidedThreads(), TerrainDiffusionConfig.braidedThreadSwayFraction(), TerrainDiffusionConfig.braidedThreadWavelengthWidths(), TerrainDiffusionConfig.braidedBeltFractionMin()); // [v38] gate + [v37] pb + drs + [v22] K + [v24] G + [v28] meander law + [v34] ccs + [v35] rb in the key
        synchronized (this) {
            return cache.get(key);
        }
    }

    private HydrologyTile getTile(long seed, int scale, boolean blockLowAltitudeSources, int tileI, int tileJ) {
        TileKey key = new TileKey(seed, scale, blockLowAltitudeSources, tileI, tileJ, ALGORITHM_VERSION, TerrainDiffusionConfig.riverWidthExaggeration(), TerrainDiffusionConfig.riverDepthExaggeration(), TerrainDiffusionConfig.meanderWavelengthWidths(), TerrainDiffusionConfig.meanderAmplitudeWidths(), TerrainDiffusionConfig.meanderValleyFraction(), TerrainDiffusionConfig.meanderMinWavelengthPx(), TerrainDiffusionConfig.meanderSecondWavelengthWidths(), TerrainDiffusionConfig.meanderSecondAmplitudeWidths(), TerrainDiffusionConfig.riverWidthModulationFraction(), TerrainDiffusionConfig.riverWidthModulationWavelengthWidths(), TerrainDiffusionConfig.bankOuterFraction(), TerrainDiffusionConfig.bankOuterWavelengthWidths(), TerrainDiffusionConfig.bankInnerFraction(), TerrainDiffusionConfig.bankInnerWavelengthWidths(), TerrainDiffusionConfig.riverReachSlopeBaselineM(), TerrainDiffusionConfig.riverCenterlineSplineCutoffWidths(), TerrainDiffusionConfig.riverPondBreachThresholdM(), TerrainDiffusionConfig.riverDepthReachSmoothWidths(), TerrainDiffusionConfig.meanderGateEnabled(), TerrainDiffusionConfig.meanderGateSlopeLow(), TerrainDiffusionConfig.meanderGateSlopeHigh(), TerrainDiffusionConfig.meanderGateFlowExp(), TerrainDiffusionConfig.braidedSlopeRef(), TerrainDiffusionConfig.braidedTransition(), TerrainDiffusionConfig.braidedWdrBoost(), TerrainDiffusionConfig.braidedThreads(), TerrainDiffusionConfig.braidedThreadSwayFraction(), TerrainDiffusionConfig.braidedThreadWavelengthWidths(), TerrainDiffusionConfig.braidedBeltFractionMin()); // [v38] gate + [v37] pb + drs + [v22] K + [v24] G + [v28] meander law + [v34] ccs + [v35] rb in the key
        synchronized (this) {
            HydrologyTile cached = cache.get(key);
            if (cached != null) {
                return cached;
            }
        }

        HydrologyTile loaded = loadTileFromDisk(key);
        if (loaded != null) {
            synchronized (this) {
                HydrologyTile raced = cache.get(key);
                if (raced != null) return raced;
                retain(key, loaded);
            }
            LOG.info("Loaded canonical hydrology tile ({}, {}) scale {} from disk cache",
                    tileJ, tileI, scale);
            return loaded;
        }

        Object lock = generationLocks.computeIfAbsent(key, k -> new Object());
        try {
            synchronized (lock) {
                // Another thread may have generated this exact tile while we waited for the lock.
                synchronized (this) {
                    HydrologyTile raced = cache.get(key);
                    if (raced != null) return raced;
                }

                int coreI0 = tileOrigin(tileI);
                int coreJ0 = tileOrigin(tileJ);
                HydrologyTile generated = generator.generate(coreI0, coreJ0, tileSize, halo, scale, blockLowAltitudeSources);
                validateTile(generated, coreI0, coreJ0);

                synchronized (this) {
                    HydrologyTile raced = cache.get(key);
                    if (raced != null) return raced;
                    retain(key, generated);
                }
                persistTileAsync(key, generated);
                return generated;
            }
        } finally {
            generationLocks.remove(key, lock);
        }
    }

    private void retain(TileKey key, HydrologyTile tile) {
        cache.put(key, tile);
        retainedBytes += tile.estimatedBytes();
        evictIfNeeded();
    }

    private void evictIfNeeded() {
        Iterator<Map.Entry<TileKey, HydrologyTile>> iterator = cache.entrySet().iterator();
        while (cache.size() > 1 && (cache.size() > maxEntries || retainedBytes > maxBytes) && iterator.hasNext()) {
            Map.Entry<TileKey, HydrologyTile> eldest = iterator.next();
            retainedBytes -= eldest.getValue().estimatedBytes();
            iterator.remove();
        }
    }

    private void validateTile(HydrologyTile tile, int coreI0, int coreJ0) {
        if (tile == null) {
            throw new IllegalStateException("Hydrology tile generator returned null");
        }
        if (tile.originI != coreI0 || tile.originJ != coreJ0 || tile.height != tileSize || tile.width != tileSize) {
            throw new IllegalStateException("Hydrology tile generator returned an unexpected tile shape/origin");
        }
        int n = Math.multiplyExact(tileSize, tileSize);
        if (tile.adjustedElevation.length != n || tile.waterMask.length != n
                || tile.waterSurface.length != n || tile.biomeIndexes.length != n) {
            throw new IllegalStateException("Hydrology tile arrays do not match the configured tile size");
        }
    }

    private int tileIndex(int coordinate) {
        long shifted = (long) coordinate - GRID_ORIGIN;
        return (int) Math.floorDiv(shifted, (long) tileSize);
    }

    private int tileOrigin(int tileIndex) {
        return Math.toIntExact(GRID_ORIGIN + (long) tileIndex * tileSize);
    }

    private static void copyIntersection(HydrologyTile tile,
                                         int requestI1, int requestJ1, int requestI2, int requestJ2, int requestWidth,
                                         short[] elevation, byte[] waterMask, short[] waterSurface, short[] biomeIndexes,
                                         byte[] snowLayers) {
        int tileI2 = tile.originI + tile.height;
        int tileJ2 = tile.originJ + tile.width;
        int copyI1 = Math.max(requestI1, tile.originI);
        int copyJ1 = Math.max(requestJ1, tile.originJ);
        int copyI2 = Math.min(requestI2, tileI2);
        int copyJ2 = Math.min(requestJ2, tileJ2);
        if (copyI2 <= copyI1 || copyJ2 <= copyJ1) return;

        int copyWidth = copyJ2 - copyJ1;
        int srcCol = copyJ1 - tile.originJ;
        int dstCol = copyJ1 - requestJ1;
        HydrologyParallel.forEachRow(copyI1, copyI2, copyWidth, worldI -> {
            int srcRow = worldI - tile.originI;
            int dstRow = worldI - requestI1;
            int srcOffset = srcRow * tile.width + srcCol;
            int dstOffset = dstRow * requestWidth + dstCol;
            System.arraycopy(tile.adjustedElevation, srcOffset, elevation, dstOffset, copyWidth);
            if (waterMask != null) {
                System.arraycopy(tile.waterMask, srcOffset, waterMask, dstOffset, copyWidth);
            }
            if (waterSurface != null) {
                System.arraycopy(tile.waterSurface, srcOffset, waterSurface, dstOffset, copyWidth);
            }
            if (biomeIndexes != null) {
                System.arraycopy(tile.biomeIndexes, srcOffset, biomeIndexes, dstOffset, copyWidth);
            }
            if (snowLayers != null && tile.snowLayers != null) {
                System.arraycopy(tile.snowLayers, srcOffset, snowLayers, dstOffset, copyWidth);
            }
        });
    }

    private HydrologyTile loadTileFromDisk(TileKey key) {
        if (!diskCacheEnabled) return null;
        Path path = diskPath(key);
        if (!Files.isRegularFile(path)) return null;

        try (InputStream raw = Files.newInputStream(path);
             DataInputStream in = new DataInputStream(new BufferedInputStream(raw, IO_BUFFER_SIZE))) {
            if (in.readInt() != DISK_MAGIC) throw new IOException("invalid magic");
            if (in.readInt() != DISK_FORMAT_VERSION) throw new IOException("unsupported disk format");
            if (in.readInt() != ALGORITHM_VERSION) throw new IOException("algorithm version mismatch");
            if (in.readLong() != key.seed) throw new IOException("seed mismatch");
            if (in.readInt() != key.scale || in.readBoolean() != key.blockLowAltitudeSources
                    || in.readInt() != key.tileI || in.readInt() != key.tileJ
                    || in.readFloat() != key.widthExaggeration
                    || in.readFloat() != key.depthExaggeration
                    || in.readFloat() != key.meanderWavelengthWidths
                    || in.readFloat() != key.meanderAmplitudeWidths
                    || in.readFloat() != key.meanderValleyFraction
                    || in.readInt() != key.meanderMinWavelengthPx
                    || in.readFloat() != key.meanderSecondWavelengthWidths
                    || in.readFloat() != key.meanderSecondAmplitudeWidths
                    || in.readFloat() != key.widthModulationFraction
                    || in.readFloat() != key.widthModulationLambdaWidths
                    || in.readFloat() != key.bankOuterFraction
                    || in.readFloat() != key.bankOuterLambdaWidths
                    || in.readFloat() != key.bankInnerFraction
                    || in.readFloat() != key.bankInnerLambdaWidths
                    || in.readFloat() != key.reachSlopeBaselineM
                    || in.readFloat() != key.centerlineSplineCutoffWidths
                    || in.readFloat() != key.pondBreachThresholdM // [v37-pond-breach] cache identity part
                    || in.readFloat() != key.depthReachSmoothWidths
                    || in.readBoolean() != key.meanderGateEnabled // [v38-steep-straight] cache identity part
                    || in.readFloat() != key.meanderGateSlopeLow // [v38-steep-straight] cache identity part
                    || in.readFloat() != key.meanderGateSlopeHigh // [v38-steep-straight] cache identity part
                    || in.readFloat() != key.meanderGateFlowExp
            || in.readFloat() != key.braidedSlopeRef // [v39-braided-wdr] cache identity part
            || in.readFloat() != key.braidedTransition // [v39-braided-wdr] cache identity part
            || in.readFloat() != key.braidedWdrBoost // [v39-braided-wdr] cache identity part
            || in.readInt() != key.braidedThreads // [v40-braided-weave] cache identity part
            || in.readFloat() != key.braidedThreadSwayFraction // [v40-braided-weave] cache identity part
            || in.readFloat() != key.braidedThreadWavelengthWidths // [v40-braided-weave] cache identity part
            || in.readFloat() != key.braidedBeltFractionMin) { // [v38-steep-straight] cache identity part // [v37-depth-reach-smooth] cache identity part + [v22] K + [v24] G + [v28] meander law + [v31] three freedoms + [v34] ccs + [v35] rb
                throw new IOException("tile key mismatch");
            }
            int originI = in.readInt();
            int originJ = in.readInt();
            int storedTileSize = in.readInt();
            int storedHalo = in.readInt();
            int n = in.readInt();
            if (storedTileSize != tileSize || storedHalo != halo || n != Math.multiplyExact(tileSize, tileSize)) {
                throw new IOException("tile configuration mismatch");
            }

            short[] elevation = readShortArray(in, n);
            short[] biomes = readShortArray(in, n);
            byte[] waterMask = in.readNBytes(n);
            if (waterMask.length != n) throw new EOFException("truncated water mask");
            short[] waterSurface = readShortArray(in, n);
            byte[] snowLayers = in.readNBytes(n);
            if (snowLayers.length != n) throw new EOFException("truncated snow layers");
            if (in.read() != -1) throw new IOException("unexpected trailing data");

            HydrologyTile tile = new HydrologyTile(originI, originJ, elevation, waterMask,
                    waterSurface, biomes, snowLayers, tileSize, tileSize);
            validateTile(tile, tileOrigin(key.tileI), tileOrigin(key.tileJ));
            return tile;
        } catch (IOException | RuntimeException exception) {
            LOG.warn("Ignoring invalid hydrology disk cache file {}: {}", path, exception.getMessage());
            try {
                Files.deleteIfExists(path);
            } catch (IOException deleteFailure) {
                LOG.debug("Could not delete invalid hydrology cache file {}", path, deleteFailure);
            }
            return null;
        }
    }

    private void persistTileAsync(TileKey key, HydrologyTile tile) {
        if (!diskCacheEnabled) return;
        Path target = diskPath(key);
        if (!PENDING_DISK_WRITES.add(target)) return;

        DISK_WRITER.execute(() -> {
            Path temporary = target.resolveSibling(target.getFileName() + ".tmp");
            try {
                Directories.createIfAbsent(target.getParent());
                try (OutputStream raw = Files.newOutputStream(temporary);
                     DataOutputStream out = new DataOutputStream(new BufferedOutputStream(raw, IO_BUFFER_SIZE))) {
                    out.writeInt(DISK_MAGIC);
                    out.writeInt(DISK_FORMAT_VERSION);
                    out.writeInt(ALGORITHM_VERSION);
                    out.writeLong(key.seed);
                    out.writeInt(key.scale);
                    out.writeBoolean(key.blockLowAltitudeSources);
                    out.writeInt(key.tileI);
                    out.writeInt(key.tileJ);
                    out.writeFloat(key.widthExaggeration); // [v22] K: cache identity part
                    out.writeFloat(key.depthExaggeration); // [v24] G: cache identity part
                    out.writeFloat(key.meanderWavelengthWidths); // [v28] meander law: cache identity part
                    out.writeFloat(key.meanderAmplitudeWidths); // [v28] meander law: cache identity part
                    out.writeFloat(key.meanderValleyFraction); // [v28] meander law: cache identity part
                    out.writeInt(key.meanderMinWavelengthPx); // [v28] meander law: cache identity part
                    out.writeFloat(key.meanderSecondWavelengthWidths); // [v31] three freedoms: cache identity part
                    out.writeFloat(key.meanderSecondAmplitudeWidths); // [v31] three freedoms: cache identity part
                    out.writeFloat(key.widthModulationFraction); // [v31] three freedoms: cache identity part
                    out.writeFloat(key.widthModulationLambdaWidths); // [v31] three freedoms: cache identity part
                    out.writeFloat(key.bankOuterFraction); // [v31] three freedoms: cache identity part
                    out.writeFloat(key.bankOuterLambdaWidths); // [v31] three freedoms: cache identity part
                    out.writeFloat(key.bankInnerFraction); // [v31] three freedoms: cache identity part
                    out.writeFloat(key.bankInnerLambdaWidths); // [v31] three freedoms: cache identity part
                    out.writeFloat(key.reachSlopeBaselineM); // [v35-profile-first] cache identity part (same slot the v33 ts float held)
                    out.writeFloat(key.centerlineSplineCutoffWidths); // [v34-centerline-spline] cache identity part
                    out.writeFloat(key.pondBreachThresholdM); // [v37-pond-breach] cache identity part
                    out.writeFloat(key.depthReachSmoothWidths);
                    out.writeBoolean(key.meanderGateEnabled); // [v38-steep-straight] cache identity part
                    out.writeFloat(key.meanderGateSlopeLow); // [v38-steep-straight] cache identity part
                    out.writeFloat(key.meanderGateSlopeHigh); // [v38-steep-straight] cache identity part
                    out.writeFloat(key.meanderGateFlowExp);
        out.writeFloat(key.braidedSlopeRef); // [v39-braided-wdr] cache identity part
        out.writeFloat(key.braidedTransition); // [v39-braided-wdr] cache identity part
        out.writeFloat(key.braidedWdrBoost); // [v39-braided-wdr] cache identity part // [v38-steep-straight] cache identity part // [v37-depth-reach-smooth] cache identity part
        out.writeInt(key.braidedThreads); // [v40-braided-weave] cache identity part
        out.writeFloat(key.braidedThreadSwayFraction); // [v40-braided-weave] cache identity part
        out.writeFloat(key.braidedThreadWavelengthWidths); // [v40-braided-weave] cache identity part
        out.writeFloat(key.braidedBeltFractionMin); // [v40-braided-weave] cache identity part
                    out.writeInt(tile.originI);
                    out.writeInt(tile.originJ);
                    out.writeInt(tileSize);
                    out.writeInt(halo);
                    out.writeInt(tile.adjustedElevation.length);
                    writeShortArray(out, tile.adjustedElevation);
                    writeShortArray(out, tile.biomeIndexes);
                    out.write(tile.waterMask);
                    writeShortArray(out, tile.waterSurface);
                    out.write(tile.snowLayers);
                }
                moveAtomically(temporary, target);
                LOG.debug("Persisted canonical hydrology tile ({}, {}) scale {} to {}",
                        key.tileJ, key.tileI, key.scale, target);
            } catch (IOException exception) {
                LOG.warn("Failed to persist hydrology tile {}: {}", target, exception.getMessage());
                try {
                    Files.deleteIfExists(temporary);
                } catch (IOException ignored) {
                    // Best effort cleanup.
                }
            } finally {
                PENDING_DISK_WRITES.remove(target);
            }
        });
    }

    private Path diskPath(TileKey key) {
        String seedDirectory = "seed-" + Long.toUnsignedString(key.seed, 16);
        return diskCacheRoot
                .resolve(seedDirectory)
                .resolve("scale-" + key.scale)
                .resolve(key.blockLowAltitudeSources ? "sources-min-775m" : "sources-unrestricted")
                .resolve("k" + key.widthExaggeration) // [v22] K part of the on-disk cache identity
                .resolve("g" + key.depthExaggeration) // [v24] G part of the on-disk cache identity
                .resolve("mw" + key.meanderWavelengthWidths + "-ma" + key.meanderAmplitudeWidths
                        + "-mv" + key.meanderValleyFraction + "-mm" + key.meanderMinWavelengthPx + "-m2" + key.meanderSecondWavelengthWidths + "-" + key.meanderSecondAmplitudeWidths + "-wm" + key.widthModulationFraction + "-" + key.widthModulationLambdaWidths + "-bo" + key.bankOuterFraction + "-" + key.bankOuterLambdaWidths + "-bi" + key.bankInnerFraction + "-" + key.bankInnerLambdaWidths + "-rb" + key.reachSlopeBaselineM + "-ccs" + key.centerlineSplineCutoffWidths + "-pb" + key.pondBreachThresholdM + "-drs" + key.depthReachSmoothWidths) // [v37] pb/drs + [v28] meander law + [v34] ccs + [v35] rb part of the on-disk cache identity
                .resolve(key.tileI + "_" + key.tileJ + ".tdh");
    }

    private static String sanitizeNamespace(String namespace) {
        if (namespace == null || namespace.isBlank()) return "default";
        String sanitized = namespace.replaceAll("[^a-zA-Z0-9._-]", "_");
        return sanitized.isBlank() ? "default" : sanitized;
    }

    private static void moveAtomically(Path source, Path target) throws IOException {
        try {
            Files.move(source, target, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
        } catch (AtomicMoveNotSupportedException ignored) {
            Files.move(source, target, StandardCopyOption.REPLACE_EXISTING);
        }
    }

    private static short[] readShortArray(DataInputStream in, int length) throws IOException {
        short[] values = new short[length];
        byte[] buffer = new byte[IO_BUFFER_SIZE - (IO_BUFFER_SIZE % 2)];
        int valueOffset = 0;
        while (valueOffset < length) {
            int valuesInChunk = Math.min(buffer.length / 2, length - valueOffset);
            int bytesInChunk = valuesInChunk * 2;
            in.readFully(buffer, 0, bytesInChunk);
            int targetOffset = valueOffset;
            HydrologyParallel.forEachIndex(0, valuesInChunk, i -> {
                int byteOffset = i * 2;
                values[targetOffset + i] = (short) (((buffer[byteOffset] & 0xFF) << 8)
                        | (buffer[byteOffset + 1] & 0xFF));
            });
            valueOffset += valuesInChunk;
        }
        return values;
    }

    private static void writeShortArray(DataOutputStream out, short[] values) throws IOException {
        byte[] buffer = new byte[IO_BUFFER_SIZE - (IO_BUFFER_SIZE % 2)];
        int valueOffset = 0;
        while (valueOffset < values.length) {
            int valuesInChunk = Math.min(buffer.length / 2, values.length - valueOffset);
            int sourceOffset = valueOffset;
            HydrologyParallel.forEachIndex(0, valuesInChunk, i -> {
                short value = values[sourceOffset + i];
                int byteOffset = i * 2;
                buffer[byteOffset] = (byte) (value >>> 8);
                buffer[byteOffset + 1] = (byte) value;
            });
            out.write(buffer, 0, valuesInChunk * 2);
            valueOffset += valuesInChunk;
        }
    }

    private record RegionShape(int height, int width, int cells) {}

    public static final class HydrologyTile {
        public final int originI;
        public final int originJ;
        public final short[] adjustedElevation;
        public final byte[] waterMask;
        public final short[] waterSurface;
        public final short[] biomeIndexes;
        /** Snow layer count per cell from the ground temperature; see {@code SnowDepth}. */
        public final byte[] snowLayers;
        public final int height;
        public final int width;

        public HydrologyTile(int originI, int originJ, short[] adjustedElevation, byte[] waterMask,
                             short[] waterSurface, short[] biomeIndexes, byte[] snowLayers, int height, int width) {
            this.originI = originI;
            this.originJ = originJ;
            this.adjustedElevation = adjustedElevation;
            this.waterMask = waterMask;
            this.waterSurface = waterSurface;
            this.biomeIndexes = biomeIndexes;
            this.snowLayers = snowLayers;
            this.height = height;
            this.width = width;
        }

        long estimatedBytes() {
            return 96L
                    + (long) adjustedElevation.length * Short.BYTES
                    + (long) waterMask.length
                    + (long) waterSurface.length * Short.BYTES
                    + (long) biomeIndexes.length * Short.BYTES
                    + (long) snowLayers.length;
        }
    }

    public record HydrologyRegion(short[] adjustedElevation, byte[] waterMask, short[] waterSurface,
                                  short[] biomeIndexes, byte[] snowLayers, int height, int width) {}

}
