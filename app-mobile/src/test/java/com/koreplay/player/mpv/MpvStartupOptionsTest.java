package com.koreplay.player.mpv;

import com.github.tvbox.osc.player.VodBufferMode;

import org.junit.Test;

import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.HashMap;
import java.util.Map;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

public class MpvStartupOptionsTest {
    private static Map<String, String> options(int mode, String config) {
        Map<String, String> result = new HashMap<>();
        MpvStartupOptions.apply(mode, config == null ? null : config.getBytes(StandardCharsets.UTF_8), result::put);
        return result;
    }

    @Test public void noPresetForStandardLiveOrUnknownMode() {
        assertTrue(options(VodBufferMode.STANDARD, null).isEmpty());
        assertTrue(options(99, "").isEmpty());
        assertEquals(Collections.singletonMap("cache", "no"),
                options(VodBufferMode.forPlayback(true), "cache=no"));
    }

    @Test public void presetsApplyWithoutConfigAndDoNotForceCacheOn() {
        Map<String, String> fast = options(VodBufferMode.FAST, null);
        Map<String, String> smooth = options(VodBufferMode.SMOOTH, null);
        assertEquals(4, fast.size());
        assertEquals(fast.keySet(), smooth.keySet());
        assertEquals("20", fast.get("cache-secs"));
        assertEquals("180", smooth.get("cache-secs"));
        assertEquals("32MiB", fast.get("demuxer-max-bytes"));
        assertEquals("160MiB", smooth.get("demuxer-max-bytes"));
        assertEquals("no", fast.get("cache-pause-initial"));
        assertEquals("yes", smooth.get("cache-pause-initial"));
        assertEquals("0.5", fast.get("cache-pause-wait"));
        assertEquals("3", smooth.get("cache-pause-wait"));
    }

    @Test public void configOverridesOnlyNamedOptionsAndKeepsLastValue() {
        Map<String, String> options = options(VodBufferMode.SMOOTH,
                "# cache-secs=10\r\ncache-pause-wait=1\r\n cache-pause-wait = 2 \n"
                        + "demuxer-max-bytes=48MiB\ncache=no\ninvalid\ncache-secs=\nuser-agent=A=B");
        assertEquals("2", options.get("cache-pause-wait"));
        assertEquals("48MiB", options.get("demuxer-max-bytes"));
        assertEquals("no", options.get("cache"));
        assertEquals("180", options.get("cache-secs"));
        assertEquals("A=B", options.get("user-agent"));
    }
}
