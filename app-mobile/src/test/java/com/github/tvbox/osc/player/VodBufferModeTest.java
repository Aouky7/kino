package com.github.tvbox.osc.player;

import com.github.tvbox.osc.util.HawkConfig;

import org.junit.Test;

import java.util.HashMap;
import java.util.Map;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

public class VodBufferModeTest {
    @Test public void preservesLegacyPreferenceAndRejectsInvalidModes() {
        assertEquals("exo_buffer_mode", HawkConfig.EXO_BUFFER_MODE);
        assertEquals(VodBufferMode.STANDARD, VodBufferMode.normalize(0));
        assertEquals(VodBufferMode.FAST, VodBufferMode.normalize(1));
        assertEquals(VodBufferMode.SMOOTH, VodBufferMode.normalize(2));
        for (Object value : new Object[]{null, -1, 3, "2", true}) {
            assertEquals(VodBufferMode.STANDARD, VodBufferMode.normalize(value));
        }
    }

    @Test public void liveRequestsBypassSavedPreference() {
        // The preference store is deliberately not initialized in JVM tests.
        assertEquals(VodBufferMode.STANDARD, VodBufferMode.forPlayback(true));
    }

    private static Map<String, Integer> ijk(int mode) {
        Map<String, Integer> options = new HashMap<>();
        IjkBufferOptions.apply(mode, options::put);
        return options;
    }

    @Test public void ijkStandardLeavesCodecProfileAlone() {
        assertTrue(ijk(VodBufferMode.STANDARD).isEmpty());
        assertTrue(ijk(-1).isEmpty());
    }

    @Test public void ijkPresetsEnableBoundedBufferingAndRaiseWatermarksForSmooth() {
        Map<String, Integer> fast = ijk(VodBufferMode.FAST);
        Map<String, Integer> smooth = ijk(VodBufferMode.SMOOTH);
        for (Map<String, Integer> options : java.util.Arrays.asList(fast, smooth)) {
            assertEquals(1, (int) options.get("packet-buffering"));
            assertEquals(0, (int) options.get("infbuf"));
            int first = options.get("first-high-water-mark-ms");
            int next = options.get("next-high-water-mark-ms");
            int last = options.get("last-high-water-mark-ms");
            assertTrue(100 <= first && first < next && next < last && last <= 5_000);
        }
        assertEquals(8 * 1024 * 1024, (int) fast.get("max-buffer-size"));
        assertEquals(15 * 1024 * 1024, (int) smooth.get("max-buffer-size"));
        for (String stage : new String[]{"first", "next", "last"}) {
            String key = stage + "-high-water-mark-ms";
            assertTrue(fast.get(key) < smooth.get(key));
        }
    }
}
