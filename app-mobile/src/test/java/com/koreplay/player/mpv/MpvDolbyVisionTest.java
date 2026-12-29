package com.koreplay.player.mpv;

import org.junit.Test;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

public class MpvDolbyVisionTest {
    @Test public void existingUsersKeepRendererAndDecoder() {
        assertFalse(MpvDolbyVision.wantsDirect(0, 0, true));
        assertFalse(MpvDolbyVision.wantsDirect(-1, 0, true));
        assertFalse(MpvDolbyVision.wantsDirect(99, 1, true));
        assertEquals("auto", MpvDolbyVision.hwdec(0, false));
        assertEquals("mediacodec", MpvDolbyVision.hwdec(1, false));
        assertEquals("no", MpvDolbyVision.hwdec(2, false));
    }

    @Test public void autoRequiresDisplayAndRechecksItAtStart() {
        assertTrue(MpvDolbyVision.wantsDirect(1, 0, true));
        assertFalse(MpvDolbyVision.wantsDirect(1, 0, false));
        assertFalse(MpvDolbyVision.useDirect(1, 0, false, true));
        assertTrue(MpvDolbyVision.useDirect(1, 1, true, true));
        assertEquals("mediacodec", MpvDolbyVision.hwdec(0, true));
    }

    @Test public void explicitDirectOnlyBypassesDisplayReporting() {
        assertTrue(MpvDolbyVision.useDirect(2, 0, false, true));
        assertTrue(MpvDolbyVision.useDirect(2, 1, true, true));
        for (int output : new int[]{1, 2}) {
            assertFalse(MpvDolbyVision.useDirect(output, 2, true, true));
            assertFalse(MpvDolbyVision.useDirect(output, 0, true, false));
            assertFalse(MpvDolbyVision.useDirect(output, 1, true, false));
        }
        assertEquals("no", MpvDolbyVision.hwdec(2, true));
    }

    @Test public void profile7ModesMatchTheBundledFork() {
        assertEquals("preserve", MpvDolbyVision.profile7(0));
        assertEquals("auto", MpvDolbyVision.profile7(1));
        assertEquals("p81", MpvDolbyVision.profile7(2));
        assertEquals("hdr10", MpvDolbyVision.profile7(3));
        assertEquals("preserve", MpvDolbyVision.profile7(99));
    }

    @Test public void trackMetadataIsNotProofOfNativeOutput() {
        assertEquals("", MpvDolbyVision.trackInfo("", ""));
        assertEquals("；杜比视界片源：P5", MpvDolbyVision.trackInfo("", "5"));
        assertEquals("；杜比视界片源：P7", MpvDolbyVision.trackInfo("7", ""));
        assertEquals("；杜比视界片源：P8", MpvDolbyVision.trackInfo("8", "8"));
        assertEquals("；杜比视界片源：P7 → P8", MpvDolbyVision.trackInfo("7", "8"));
    }
}
