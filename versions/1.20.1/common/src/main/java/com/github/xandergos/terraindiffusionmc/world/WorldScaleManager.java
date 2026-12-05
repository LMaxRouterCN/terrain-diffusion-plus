package com.github.xandergos.terraindiffusionmc.world;

import com.github.xandergos.terraindiffusionmc.config.TerrainDiffusionConfig;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.storage.LevelResource;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.stream.Stream;

/** Runtime access for world-scoped terrain generation settings. */
public final class WorldScaleManager {
    public static final int DEFAULT_SCALE = 2;
    private static final int MIN_SCALE = 1;
    public static final int MAX_SCALE = 6;
    public static final float MINIMUM_SOURCE_ELEVATION_METERS = 775.0f;
    public static final boolean DEFAULT_BLOCK_LOW_ALTITUDE_SOURCES = false;

    private static volatile int currentScale = DEFAULT_SCALE;
    private static volatile boolean blockLowAltitudeSources = DEFAULT_BLOCK_LOW_ALTITUDE_SOURCES;
    private static volatile boolean terrainDiffusionWorldActive;

    private WorldScaleManager() {}

    public static void initializeForWorld(ServerLevel serverWorld, boolean terrainDiffusionWorld) {
        terrainDiffusionWorldActive = terrainDiffusionWorld;
        if (!terrainDiffusionWorld) {
            currentScale = DEFAULT_SCALE;
            blockLowAltitudeSources = DEFAULT_BLOCK_LOW_ALTITUDE_SOURCES;
            return;
        }
        WorldScaleSettingsState state = serverWorld.getDataStorage().computeIfAbsent(
                WorldScaleSettingsState::load, WorldScaleSettingsState::createDefault,
                WorldScaleSettingsState.DATA_NAME);
        if (!state.hasExplicitSettings()) {
            // 三个分支 (2026-12-05, 默认缩放配置化):
            // 1. 全新世界 + 创建界面确认值(pending) -> 用玩家选的值 (单人游戏创建流程)
            // 2. 全新世界 + 无确认值 (专用服务器没有创建界面) -> 用配置值 world_scale.default
            // 3. 已有区块但无记录 -> 记录系统出现之前的老世界, 只可能是 2 倍地形;
            //    此时残留的 pending (点过完成却取消创建) 必须丢弃, 不能污染老世界
            // English: a brand-new world honours the creation-screen pending value, or falls
            // back to the configured default when none exists (dedicated servers); a world
            // that already has chunks but no record predates the record system and can only
            // be scale 2 -- a stale pending from an abandoned creation screen is discarded.
            boolean brandNewWorld = !hasGeneratedChunks(serverWorld);
            WorldScaleSelectionState.PendingSettings pending = WorldScaleSelectionState.consumePendingSettings();
            int scale;
            boolean sourcePolicy;
            if (pending != null && brandNewWorld) {
                scale = pending.scale();
                sourcePolicy = pending.blockLowAltitudeSources();
            } else if (brandNewWorld) {
                scale = getConfiguredDefaultScale();
                sourcePolicy = DEFAULT_BLOCK_LOW_ALTITUDE_SOURCES;
            } else {
                scale = DEFAULT_SCALE;
                sourcePolicy = DEFAULT_BLOCK_LOW_ALTITUDE_SOURCES;
            }
            state.setSettings(scale, sourcePolicy);
        }
        currentScale = clampScale(state.getScale());
        blockLowAltitudeSources = state.shouldBlockLowAltitudeSources();
    }

    /** Compatibility entrypoint for older loader hooks. */
    public static void initializeForWorld(ServerLevel serverWorld) {
        initializeForWorld(serverWorld, true);
    }

    public static int getCurrentScale() { return currentScale; }
    public static boolean shouldBlockLowAltitudeSources() { return blockLowAltitudeSources; }
    public static boolean isTerrainDiffusionWorldActive() { return terrainDiffusionWorldActive; }

    public static void setCurrentSettings(ServerLevel serverWorld, int configuredScale,
                                          boolean blockSourcesBelow775m) {
        WorldScaleSettingsState state = serverWorld.getDataStorage().computeIfAbsent(
                WorldScaleSettingsState::load, WorldScaleSettingsState::createDefault,
                WorldScaleSettingsState.DATA_NAME);
        state.setSettings(configuredScale, blockSourcesBelow775m);
        currentScale = state.getScale();
        blockLowAltitudeSources = state.shouldBlockLowAltitudeSources();
    }

    public static void setCurrentScale(ServerLevel serverWorld, int configuredScale) {
        setCurrentSettings(serverWorld, configuredScale, blockLowAltitudeSources);
    }

    /**
     * Config-driven default scale ({@code world_scale.default}), clamped to the valid range.
     * Pre-fills the creation screen's input and seeds brand-new worlds that have no creation
     * screen (dedicated servers). Worlds that predate the per-world scale record never use it:
     * those fall back to {@link #DEFAULT_SCALE} -- see {@link #initializeForWorld}.
     */
    public static int getConfiguredDefaultScale() {
        return clampScale(TerrainDiffusionConfig.worldScaleDefault());
    }

    /**
     * Whether any overworld chunk was ever written to disk for this save. Runs on world load,
     * before this session generates anything, so region files can only come from an earlier
     * session. An unreadable region folder counts as "has chunks": the safe way to be wrong is
     * a new world at scale {@link #DEFAULT_SCALE}, never an old world at a seam-cutting scale.
     */
    private static boolean hasGeneratedChunks(ServerLevel serverWorld) {
        Path regionDir = serverWorld.getServer().getWorldPath(LevelResource.ROOT).resolve("region");
        if (!Files.isDirectory(regionDir)) {
            return false;
        }
        try (Stream<Path> entries = Files.list(regionDir)) {
            return entries.anyMatch(entry -> entry.toString().endsWith(".mca"));
        } catch (IOException e) {
            return true;
        }
    }
    public static int clampScale(int configuredScale) {
        return Math.max(MIN_SCALE, Math.min(MAX_SCALE, configuredScale));
    }
}
