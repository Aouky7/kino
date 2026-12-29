package com.github.tvbox.osc.player;

import com.github.tvbox.osc.util.HawkConfig;
import com.orhanobut.hawk.Hawk;

/** Shared preference, not a shared buffer: each engine owns its queues and thresholds. */
public final class VodBufferMode {
    public static final int STANDARD = 0;
    public static final int FAST = 1;
    public static final int SMOOTH = 2;

    private VodBufferMode() {}

    public static int normalize(Object value) {
        if (Integer.valueOf(FAST).equals(value)) return FAST;
        if (Integer.valueOf(SMOOTH).equals(value)) return SMOOTH;
        return STANDARD;
    }

    public static int saved() {
        // Keep the original key so upgrades, backups and restoring defaults agree.
        return normalize(Hawk.get(HawkConfig.EXO_BUFFER_MODE, STANDARD));
    }

    public static int forPlayback(boolean live) {
        // Detail playback marks its request; the dedicated TV screen sets PLAYER_IS_LIVE.
        return live || Hawk.get(HawkConfig.PLAYER_IS_LIVE, false) ? STANDARD : saved();
    }
}
