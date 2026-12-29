package com.koreplay.player.mpv;

import org.junit.Test;

import java.util.HashMap;
import java.util.Map;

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

    @Test public void normalVideoAndDolbyVisionAreSeparateOptIns() {
        MpvDolbyVision.Screen dv = new MpvDolbyVision.Screen(true, true, 950);
        assertEquals(0, MpvDolbyVision.routes(0, 0, 0, 0, 0, dv, true));
        assertEquals(MpvDolbyVision.DV_DIRECT, MpvDolbyVision.routes(1, 0, 0, 0, 0, dv, true));
        assertEquals(MpvDolbyVision.VIDEO_DIRECT, MpvDolbyVision.routes(0, 1, 1, 0, 0, dv, true));
        assertEquals(MpvDolbyVision.DV_DIRECT | MpvDolbyVision.VIDEO_DIRECT,
                MpvDolbyVision.routes(1, 0, 1, 3, 1, dv, true));
        assertEquals(0, MpvDolbyVision.routes(1, 0, 0, 0, 0, MpvDolbyVision.Screen.UNKNOWN, true));
        assertEquals(0, MpvDolbyVision.routes(2, 2, 1, 3, 1, dv, true));
        assertEquals(0, MpvDolbyVision.routes(2, 0, 1, 3, 1, dv, false));
    }

    @Test public void conversionRequiresEveryCompatibilityCondition() {
        MpvDolbyVision.Screen plus = new MpvDolbyVision.Screen(false, true, 800);
        int video = MpvDolbyVision.VIDEO_DIRECT;
        assertEquals(video | MpvDolbyVision.HDR10_PLUS, MpvDolbyVision.routes(1, 0, 1, 3, 1, plus, true));
        assertEquals(video, MpvDolbyVision.routes(1, 0, 1, 3, 0, plus, true));
        assertEquals(video, MpvDolbyVision.routes(1, 1, 1, 3, 1, plus, true));
        assertEquals(video, MpvDolbyVision.routes(0, 0, 1, 3, 1, MpvDolbyVision.Screen.UNKNOWN, true));
        assertEquals(video | MpvDolbyVision.DV_DIRECT, MpvDolbyVision.routes(2, 0, 1, 3, 1, plus, true));
        for (int mode : new int[]{0, 1, 2, 99}) {
            assertEquals(video, MpvDolbyVision.routes(1, 0, 1, mode, 1, plus, true));
        }
        assertEquals(0, MpvDolbyVision.routes(1, 0, 0, 3, 1, plus, true));
        assertEquals(0, MpvDolbyVision.routes(1, 0, 1, 3, 1, plus, false));
        assertEquals(0, MpvDolbyVision.routes(1, 2, 1, 3, 1, plus, true));
    }

    @Test public void displayPeakIsBoundedAndUnknownDoesNotOverrideTheRenderer() {
        assertEquals(0, MpvDolbyVision.Screen.UNKNOWN.peak);
        assertEquals(801, new MpvDolbyVision.Screen(true, false, 800.6f).peak);
        assertEquals(10000, new MpvDolbyVision.Screen(false, true, 10000f).peak);
        for (float value : new float[]{-1f, 0f, 10001f, Float.NaN, Float.POSITIVE_INFINITY}) {
            assertEquals(0, new MpvDolbyVision.Screen(true, false, value).peak);
        }
    }

    @Test public void audioDecoderIsIndependentOfVideoMode() {
        assertEquals("auto", MpvDolbyVision.audioDecoder(0));
        assertEquals("hardware", MpvDolbyVision.audioDecoder(1));
        assertEquals("software", MpvDolbyVision.audioDecoder(2));
        assertEquals("ffmpeg", MpvDolbyVision.audioDecoder(3));
        assertEquals("auto", MpvDolbyVision.audioDecoder(99));
    }

    @Test public void outputReportsOnlyObservedBackendAndTrackConversion() {
        assertEquals("", MpvDolbyVision.outputInfo("", "", "no"));
        assertEquals("；Vulkan", MpvDolbyVision.outputInfo("androidvk", "", ""));
        assertEquals("；OpenGL ES；P5 回退：init failed", MpvDolbyVision.outputInfo("android", "init failed", ""));
        assertEquals("；轨道已启用 HDR10+ 合成", MpvDolbyVision.outputInfo("", "", "yes"));
    }

    @Test public void sourceVideoInfoDoesNotClaimDisplayMode() {
        assertEquals("", MpvDolbyVision.videoInfo(null));
        Map<String, String> values = new HashMap<>();
        assertEquals("", MpvDolbyVision.videoInfo(values));
        values.put("video-params/pixelformat", "yuv420p10le");
        values.put("video-params/primaries", "bt.2020");
        values.put("video-params/gamma", "pq");
        values.put("container-fps", "25");
        String text = MpvDolbyVision.videoInfo(values);
        assertTrue(text.contains("像素格式：yuv420p10le"));
        assertTrue(text.contains("色域：bt.2020"));
        assertTrue(text.contains("传递函数：pq"));
        assertTrue(text.contains("色彩矩阵：未知"));
        assertTrue(text.contains("帧率：25"));
        assertTrue(!text.contains("HDR10+") && !text.contains("显示模式："));
    }
}
