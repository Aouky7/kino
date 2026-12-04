package com.koreplay.player.mpv;

import android.content.Context;
import android.os.Handler;
import android.view.Surface;
import is.xyz.mpv.MPVLib;

public final class DecoderCheck {
    private static int checks;
    private static void check(boolean value, String message) {
        checks++;
        if (!value) throw new AssertionError(message);
    }

    private static void expect(Context context, int mode, String hwdec, String fallback, String actual) {
        MpvPlayer.setVideoDecodeMode(context, mode);
        check(MpvPlayer.getVideoDecodeMode(context) == mode, "Preference roundtrip " + mode);
        MpvPlayer player = (MpvPlayer) MpvPlayerFactory.create().createPlayer(context);
        AdapterCheck.Events events = new AdapterCheck.Events();
        player.setPlayerEventListener(events);
        player.initPlayer();
        player.setDataSource("/test/decode.mp4", null);
        player.setSurface(new Surface());
        player.prepareAsync();
        Handler.drain();
        check(hwdec.equals(MPVLib.options.get("hwdec")), "hwdec mode " + mode);
        check(fallback.equals(MPVLib.options.get("hwdec-software-fallback")), "fallback mode " + mode);
        MPVLib.properties.put("hwdec-current", actual);
        MPVLib.properties.put("video-codec-name", "h264 (High)");
        MPVLib.properties.put("current-vo", "gpu");
        AdapterCheck.loaded();
        check(events.prepared == 1, "Prepared mode " + mode);
        check(actual.equals(player.getHwdecCurrent()), "Actual hwdec mode " + mode);
        check("h264 (High)".equals(player.getVideoDecoder()) && "gpu".equals(player.getVideoOutput()), "Cached codec/output");
        String info = player.getDecoderInfo();
        check(info.contains("实际：") && info.contains("编码：h264 (High)") && info.contains("输出：gpu"), "Readable decoder report");
        check(info.contains(mode == 0 ? "请求：自动" : mode == 1 ? "请求：硬件" : "请求：FFmpeg 软件"), "Requested mode kept separate");
        int queries = MPVLib.queries;
        player.getHwdecCurrent(); player.getVideoDecoder(); player.getVideoOutput(); player.getDecoderInfo();
        check(MPVLib.queries == queries, "Getters never query native");
        MPVLib.properties.put("hwdec-current", "mediacodec-copy");
        MPVLib.emitProperty("hwdec-current", "mediacodec-copy");
        Handler.drain();
        check("mediacodec-copy".equals(player.getHwdecCurrent()), "Property callback refreshes snapshot");
        AdapterCheck.close(player);
        check(player.getHwdecCurrent().isEmpty(), "Release clears decoder snapshot");
    }

    public static void main(String[] args) {
        Context context = new Context();
        check(MpvPlayer.getVideoDecodeMode(context) == 0, "Default auto");
        MpvPlayer.setVideoDecodeMode(context, 0);
        MpvPlayer.setVideoDecodeMode(context, 1);
        MpvPlayer.setVideoDecodeMode(context, 2);
        check(MpvPlayer.getVideoDecodeMode(context) == 2, "Independent persisted mode");
        boolean rejected = false;
        try { MpvPlayer.setVideoDecodeMode(context, 3); }
        catch (IllegalArgumentException expected) { rejected = true; }
        check(rejected && MpvPlayer.getVideoDecodeMode(context) == 2, "Reject invalid mode without overwriting stored value");
        expect(context, 0, "auto", "yes", "no");
        expect(context, 1, "mediacodec", "no", "mediacodec");
        expect(context, 2, "no", "yes", "no");
        check(MPVLib.creates == MPVLib.destroys && MPVLib.creates == MPVLib.barriers, "Decoder sessions obey shutdown barrier");
        System.out.println("DECODER_CHECK_PASS checks=" + checks + " creates=" + MPVLib.creates);
    }
}
