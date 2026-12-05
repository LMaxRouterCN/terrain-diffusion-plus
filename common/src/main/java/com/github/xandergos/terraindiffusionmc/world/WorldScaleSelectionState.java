package com.github.xandergos.terraindiffusionmc.world;

import java.util.concurrent.atomic.AtomicReference;

/** In-memory handoff for terrain settings selected in the single-player world creation UI. */
public final class WorldScaleSelectionState {
    private static final AtomicReference<PendingSettings> PENDING_SETTINGS = new AtomicReference<>();

    private WorldScaleSelectionState() {}

    public static void setPendingSettings(int selectedScale, boolean blockLowAltitudeSources) {
        PENDING_SETTINGS.set(new PendingSettings(
                WorldScaleManager.clampScale(selectedScale), blockLowAltitudeSources));
    }

    /** Compatibility helper for callers that only update scale. */
    public static void setPendingScale(int selectedScale) {
        setPendingSettings(selectedScale, getPendingBlockLowAltitudeSourcesOrDefault());
    }

    public static PendingSettings consumePendingSettings() {
        return PENDING_SETTINGS.getAndSet(null);
    }

    public static Integer consumePendingScale() {
        PendingSettings settings = consumePendingSettings();
        return settings == null ? null : settings.scale();
    }

    /**
     * Scale the creation screen pre-fills its input with: the selection the player already
     * confirmed this session, otherwise the configured default ({@code world_scale.default}).
     * Pre-filling is display-only -- nothing is stored unless the screen's Done button is pressed.
     */
    public static int getPendingScaleOrDefault() {
        PendingSettings settings = PENDING_SETTINGS.get();
        return settings == null ? WorldScaleManager.getConfiguredDefaultScale() : settings.scale();
    }

    public static boolean getPendingBlockLowAltitudeSourcesOrDefault() {
        PendingSettings settings = PENDING_SETTINGS.get();
        return settings == null
                ? WorldScaleManager.DEFAULT_BLOCK_LOW_ALTITUDE_SOURCES
                : settings.blockLowAltitudeSources();
    }

    public record PendingSettings(int scale, boolean blockLowAltitudeSources) {}
}
