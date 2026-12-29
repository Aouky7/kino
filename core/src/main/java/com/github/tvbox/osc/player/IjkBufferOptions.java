package com.github.tvbox.osc.player;

import java.util.function.ObjIntConsumer;

/** Apply after the IJK codec profile. Standard leaves the source's options untouched. */
final class IjkBufferOptions {
    private IjkBufferOptions() {}

    static void apply(int mode, ObjIntConsumer<String> option) {
        if (mode != VodBufferMode.FAST && mode != VodBufferMode.SMOOTH) return;
        boolean fast = mode == VodBufferMode.FAST;
        // A source profile can disable packet buffering or request an unbounded queue.
        // Both flags belong to the player, not the FFmpeg format options.
        option.accept("packet-buffering", 1);
        option.accept("infbuf", 0);
        // Stay within upstream IJK's 15 MiB packet queue. Watermarks do not guarantee
        // that this many seconds will fit, particularly on high-bitrate streams.
        option.accept("max-buffer-size", (fast ? 8 : 15) * 1024 * 1024);
        option.accept("first-high-water-mark-ms", fast ? 100 : 1_000);
        option.accept("next-high-water-mark-ms", fast ? 500 : 2_000);
        option.accept("last-high-water-mark-ms", fast ? 2_000 : 5_000);
    }
}
