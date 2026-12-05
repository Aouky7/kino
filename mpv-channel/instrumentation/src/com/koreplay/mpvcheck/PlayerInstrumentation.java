package com.koreplay.mpvcheck;

import android.app.Activity;
import android.app.Application;
import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.os.Bundle;
import android.os.ParcelFileDescriptor;
import android.os.Process;
import android.os.SystemClock;
import android.util.Base64;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.TextView;
import java.io.ByteArrayOutputStream;
import java.io.BufferedReader;
import java.io.FileReader;
import java.util.LinkedHashSet;
import java.util.Set;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.lang.reflect.Method;
import java.security.MessageDigest;
import java.util.concurrent.atomic.AtomicReference;
import org.json.JSONObject;

/** Same-signer integration test: use the real target loader, routing and VideoView. */
public final class PlayerInstrumentation extends Instrumentation {
    private Bundle arguments;
    private volatile Activity activity;
    private volatile String activityResumeObserver;
    private volatile long activityResumedAt = -1L;
    private Application targetApplication;
    private Application.ActivityLifecycleCallbacks activityCallbacks;
    private ClassLoader loader;
    private Class<?> videoType;
    private Class<?> helperType;
    private FrameLayout overlay;
    private TextView caption;
    private Object video;
    private int completeState;
    private int errorState;
    private String fixture;
    private String runId;
    private int assertions;
    private boolean decoderModes;
    private Class<?> mpvType;
    private Method getVideoDecodeModeMethod;
    private Method setVideoDecodeModeMethod;
    private Object playbackPrefs;
    private Method getEngineMethod;
    private Method setEngineMethod;
    private Integer originalVideoDecodeMode;
    private Integer originalEngine;

    interface Action { Object run() throws Exception; }
    interface Condition { boolean ready() throws Exception; }

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        arguments = args == null ? new Bundle() : args;
        start();
    }

    @Override public void callActivityOnResume(Activity target) {
        super.callActivityOnResume(target);
        recordActivityResume(target, "instrumentation");
    }

    private void recordActivityResume(Activity target, String observer) {
        if (target.getClass().getName().equals("com.github.tvbox.osc.mobile.MainActivity")) {
            activity = target;
            activityResumeObserver = observer;
            activityResumedAt = SystemClock.elapsedRealtime();
        }
    }

    private void watchActivityLifecycle() {
        targetApplication = (Application) getTargetContext().getApplicationContext();
        activityCallbacks = new Application.ActivityLifecycleCallbacks() {
            @Override public void onActivityCreated(Activity target, Bundle state) { }
            @Override public void onActivityStarted(Activity target) { }
            @Override public void onActivityResumed(Activity target) { recordActivityResume(target, "application"); }
            @Override public void onActivityPaused(Activity target) { }
            @Override public void onActivityStopped(Activity target) { }
            @Override public void onActivitySaveInstanceState(Activity target, Bundle state) { }
            @Override public void onActivityDestroyed(Activity target) { }
        };
        targetApplication.registerActivityLifecycleCallbacks(activityCallbacks);
    }

    private void clearActivityLifecycleObserver() {
        if (targetApplication != null && activityCallbacks != null) {
            targetApplication.unregisterActivityLifecycleCallbacks(activityCallbacks);
            activityCallbacks = null;
        }
    }

    private Object main(Action action) throws Exception {
        AtomicReference<Object> result = new AtomicReference<>();
        AtomicReference<Throwable> error = new AtomicReference<>();
        runOnMainSync(() -> {
            try { result.set(action.run()); } catch (Throwable problem) { error.set(problem); }
        });
        if (error.get() != null) throw new RuntimeException(error.get());
        return result.get();
    }

    private String shell(String command) throws Exception {
        try (InputStream input = new ParcelFileDescriptor.AutoCloseInputStream(
                     getUiAutomation(1).executeShellCommand(command));
             ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[4096];
            for (int read; (read = input.read(buffer)) >= 0;) if (read > 0) output.write(buffer, 0, read);
            return output.toString("UTF-8");
        }
    }

    private Object call(Object owner, String name, Class<?>[] types, Object... values) throws Exception {
        return owner.getClass().getMethod(name, types).invoke(owner, values);
    }

    private Object staticCall(Method method, Object... values) throws Exception {
        return method.invoke(null, values);
    }

    private Object get(String name) throws Exception {
        return main(() -> call(video, name, new Class<?>[0]));
    }

    private long position() throws Exception { return ((Number) get("getCurrentPosition")).longValue(); }
    private int state() throws Exception { return ((Number) get("getCurrentPlayState")).intValue(); }

    private void emit(String event, Object... pairs) throws Exception {
        JSONObject record = new JSONObject().put("event", event).put("runId", runId)
                .put("elapsedMs", SystemClock.elapsedRealtime()).put("pid", Process.myPid());
        for (int index = 0; index < pairs.length; index += 2) record.put((String) pairs[index], pairs[index + 1]);
        Bundle status = new Bundle();
        status.putString("event", record.toString());
        sendStatus(1, status);
    }

    private void require(boolean passed, String name, Object... detail) throws Exception {
        emit("assertion", "name", name, "passed", passed, "detail", new org.json.JSONArray(detail));
        if (!passed) throw new AssertionError(name);
        assertions++;
    }

    private void until(String name, long timeout, Condition condition) throws Exception {
        long deadline = SystemClock.elapsedRealtime() + timeout;
        while (SystemClock.elapsedRealtime() < deadline) {
            if (condition.ready()) return;
            SystemClock.sleep(80);
        }
        throw new AssertionError("Timed out: " + name + ", state=" + (video == null ? "none" : state()));
    }

    private static String sha(InputStream input) throws Exception {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        byte[] buffer = new byte[65536];
        for (int read; (read = input.read(buffer)) >= 0;) if (read > 0) digest.update(buffer, 0, read);
        StringBuilder value = new StringBuilder();
        for (byte b : digest.digest()) value.append(String.format(java.util.Locale.ROOT, "%02x", b & 255));
        return value.toString();
    }

    private void prepareDecoderPreferences() throws Exception {
        mpvType = loader.loadClass("com.koreplay.player.mpv.MpvPlayer");
        getVideoDecodeModeMethod = mpvType.getMethod("getVideoDecodeMode", Context.class);
        setVideoDecodeModeMethod = mpvType.getMethod("setVideoDecodeMode", Context.class, int.class);
        originalVideoDecodeMode = ((Number) main(() -> staticCall(getVideoDecodeModeMethod, getTargetContext()))).intValue();
        emit("decoder_preference_captured", "videoDecodeMode", originalVideoDecodeMode);
        Class<?> prefsType = loader.loadClass("com.github.tvbox.osc.mobile.ui.player.PlaybackPrefs");
        playbackPrefs = prefsType.getField("INSTANCE").get(null);
        getEngineMethod = prefsType.getMethod("getEngine");
        setEngineMethod = prefsType.getMethod("setEngine", int.class);
        originalEngine = ((Number) main(() -> getEngineMethod.invoke(playbackPrefs))).intValue();
        emit("default_engine_captured", "engine", originalEngine);
    }

    private void setDecoderMode(int mode, String label) throws Exception {
        main(() -> { staticCall(setVideoDecodeModeMethod, getTargetContext(), mode); return null; });
        int readback = ((Number) main(() -> staticCall(getVideoDecodeModeMethod, getTargetContext()))).intValue();
        require(readback == mode, label + "_requested_mode_readback", mode, readback);
        emit("decoder_mode_requested", "label", label, "requestedMode", mode, "readbackMode", readback);
    }

    private String mpvGetter(Object player, String name) throws Exception {
        return (String) main(() -> call(player, name, new Class<?>[0]));
    }

    private int trackInfoId(Object bean) throws Exception {
        return bean.getClass().getField("trackId").getInt(bean);
    }

    private static String classifyHwdecCurrent(String current) {
        String normalized = current == null ? "" : current.trim();
        return normalized.isEmpty() ? "unconfirmed" : ("no".equalsIgnoreCase(normalized) ? "software" : "hardware");
    }

    private void decoderObservation(int requestedMode, String label) throws Exception {
        Object player = get("getMediaPlayer");
        require(player != null && mpvType.isInstance(player), label + "_mpv_player", player == null ? "null" : player.getClass().getName());
        Object trackInfo = main(() -> call(player, "getTrackInfo", new Class<?>[0]));
        java.util.List<?> audioTracks = (java.util.List<?>) trackInfo.getClass().getField("audio").get(trackInfo);
        java.util.List<?> videoTracks = (java.util.List<?>) trackInfo.getClass().getField("video").get(trackInfo);
        require(!audioTracks.isEmpty(), label + "_audio_tracks_present", audioTracks.size());
        require(!videoTracks.isEmpty(), label + "_video_tracks_present", videoTracks.size());
        int audioId = trackInfoId(audioTracks.get(0));
        int videoId = trackInfoId(videoTracks.get(0));
        require(audioId > 0 && videoId > 0, label + "_track_ids_valid", audioId, videoId);
        String info = mpvGetter(player, "getDecoderInfo");
        String hwdec = mpvGetter(player, "getHwdecCurrent");
        String decoder = mpvGetter(player, "getVideoDecoder");
        String output = mpvGetter(player, "getVideoOutput");
        String classification = classifyHwdecCurrent(hwdec);
        if (requestedMode == 1) require("hardware".equals(classification), label + "_hardware_confirmed", hwdec, decoder, output);
        if (requestedMode == 2) require("software".equals(classification), label + "_software_confirmed", hwdec, decoder, output);
        emit("decoder_observation", "label", label, "requestedMode", requestedMode,
                "hwdecCurrent", hwdec == null ? "" : hwdec, "videoDecoder", decoder == null ? "" : decoder,
                "videoOutput", output == null ? "" : output, "decoderInfo", info == null ? "" : info,
                "classification", classification, "requestedActualSeparated", true,
                "audioTrackCount", audioTracks.size(), "videoTrackCount", videoTracks.size(),
                "audioTrackId", audioId, "videoTrackId", videoId);
    }

    private void decoderControls(String label) throws Exception {
        main(() -> call(video, "pause", new Class<?>[0]));
        until(label + " pause", 3000, () -> !((Boolean) get("isPlaying")));
        long pausedAt = position();
        SystemClock.sleep(500);
        require(Math.abs(position() - pausedAt) <= 250, label + "_pause_holds", pausedAt, position());
        main(() -> call(video, "start", new Class<?>[0]));
        final long resumeFrom = pausedAt;
        until(label + " resume", 4000, () -> position() > resumeFrom + 250);
        require(true, label + "_resume");
        main(() -> call(video, "seekTo", new Class<?>[]{long.class}, 8000L));
        until(label + " seek", 5000, () -> position() >= 7500 && position() <= 11000);
        require(true, label + "_seek", position());
    }

    private void runDecoderModes() throws Exception {
        for (int mode = 0; mode <= 2; mode++) {
            String label = "decoder_mode_" + mode;
            setDecoderMode(mode, label);
            try {
                open(3, fixture);
                ready(3, label);
                decoderObservation(mode, label);
                decoderControls(label);
                emit("decoder_mode_pass", "mode", mode, "label", label);
            } finally {
                releaseView();
            }
        }
    }

    private boolean restoreDecoderPreferences() {
        if (!decoderModes) return true;
        boolean restored = true;
        if (originalVideoDecodeMode != null) {
            try {
                final int original = originalVideoDecodeMode;
                main(() -> { staticCall(setVideoDecodeModeMethod, getTargetContext(), original); return null; });
                int readback = ((Number) main(() -> staticCall(getVideoDecodeModeMethod, getTargetContext()))).intValue();
                if (readback != original) throw new AssertionError("video decode preference restore readback=" + readback);
                emit("preference_restored", "name", "videoDecodeMode", "value", original);
            } catch (Throwable problem) {
                emitRestoreFailure("videoDecodeMode", problem);
                restored = false;
            }
        }
        if (playbackPrefs != null && originalEngine != null && getEngineMethod != null && setEngineMethod != null) {
            try {
                final int original = originalEngine;
                int current = ((Number) main(() -> getEngineMethod.invoke(playbackPrefs))).intValue();
                if (current != original) main(() -> { setEngineMethod.invoke(playbackPrefs, original); return null; });
                int readback = ((Number) main(() -> getEngineMethod.invoke(playbackPrefs))).intValue();
                if (readback != original) throw new AssertionError("default engine restore readback=" + readback);
                emit("preference_restored", "name", "defaultEngine", "value", original, "wasChanged", current != original);
            } catch (Throwable problem) {
                emitRestoreFailure("defaultEngine", problem);
                restored = false;
            }
        }
        return restored;
    }

    private void emitRestoreFailure(String name, Throwable problem) {
        try { emit("restoration_failure", "name", name, "error", problem.toString()); } catch (Exception ignored) { }
    }

    private void prepare() throws Exception {
        loader = getTargetContext().getClassLoader();
        videoType = loader.loadClass("xyz.doikki.videoplayer.player.VideoView");
        helperType = loader.loadClass("com.github.tvbox.osc.util.PlayerHelper");
        completeState = videoType.getField("STATE_PLAYBACK_COMPLETED").getInt(null);
        errorState = videoType.getField("STATE_ERROR").getInt(null);
        String apk;
        try (InputStream input = new FileInputStream(getTargetContext().getApplicationInfo().sourceDir)) { apk = sha(input); }
        emit("environment", "package", getTargetContext().getPackageName(), "apkSha256", apk,
                "classLoader", loader.toString(), "physicalAudioWitness", false);
        File media = new File(getTargetContext().getCacheDir(), "kore-mpv-p0-f6863173.mp4");
        if (!media.exists()) {
            try (InputStream input = getContext().getAssets().open("sample.mp4"); FileOutputStream output = new FileOutputStream(media)) {
                byte[] buffer = new byte[65536];
                for (int read; (read = input.read(buffer)) >= 0;) if (read > 0) output.write(buffer, 0, read);
            }
        }
        String mediaSha;
        try (InputStream input = new FileInputStream(media)) { mediaSha = sha(input); }
        require(mediaSha.equals("f6863173c19ebc6dba5c427f611056455b24720d26e1aa10840f02d6ebda062e"), "fixed_fixture_sha256");
        fixture = media.getAbsolutePath();
        Intent intent = getTargetContext().getPackageManager().getLaunchIntentForPackage(getTargetContext().getPackageName());
        if (intent == null) throw new AssertionError("No launcher activity");
        watchActivityLifecycle();
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
        String component = intent.getComponent().flattenToString();
        emit("launch_requested", "component", component);
        emit("main_start_shell_begin");
        String launch = shell("am start -W -n " + component
                + " -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -f 0x10008000");
        emit("main_start_shell_return", "output", launch);
        if (!launch.contains("Status: ok")) throw new AssertionError("MainActivity launch failed: " + launch);
        until("main activity resumed", 60000, () -> activity != null);
        require(true, "launcher_activity_resumed", activity.getClass().getName());
        emit("activity_resume_observed", "observer", activityResumeObserver, "resumedAtElapsedMs", activityResumedAt);
        main(() -> {
            overlay = new FrameLayout(activity);
            overlay.setBackgroundColor(0xff000000);
            ((ViewGroup) activity.findViewById(android.R.id.content)).addView(overlay,
                    new ViewGroup.LayoutParams(-1, -1));
            caption = new TextView(activity);
            caption.setTextColor(0xffffffff);
            caption.setBackgroundColor(0xff000000);
            caption.setTextSize(18);
            return null;
        });
    }

    private void releaseView() throws Exception {
        main(() -> {
            if (video != null) {
                call(video, "release", new Class<?>[0]);
                overlay.removeView((View) video);
                video = null;
            }
            return null;
        });
    }

    private void open(int engine, String path) throws Exception {
        releaseView();
        main(() -> {
            video = loader.loadClass("com.github.tvbox.osc.player.MyVideoView").getConstructor(Context.class).newInstance(activity);
            call(video, "setProgressManager", new Class<?>[]{loader.loadClass("xyz.doikki.videoplayer.player.ProgressManager")}, new Object[]{null});
            call(video, "setEnableAudioFocus", new Class<?>[]{boolean.class}, false);
            JSONObject config = new JSONObject().put("pl", engine).put("pr", 1).put("sc", 0).put("ijk", "硬解码");
            helperType.getMethod("updateCfg", videoType, JSONObject.class, int.class).invoke(null, video, config, engine);
            overlay.addView((View) video, new FrameLayout.LayoutParams(-1, -1));
            if (caption.getParent() == overlay) overlay.removeView(caption);
            caption.setText("Kore 真实插件通道测试 · engine=" + engine + "\n" + runId);
            overlay.addView(caption, new FrameLayout.LayoutParams(-1, -2));
            call(video, "setUrl", new Class<?>[]{String.class}, path);
            call(video, "start", new Class<?>[0]);
            call(video, "setVolume", new Class<?>[]{float.class, float.class}, 0.15f, 0.15f);
            return null;
        });
        emit("open_requested", "engine", engine, "validFixture", path.equals(fixture));
    }

    private void ready(int engine, String label) throws Exception {
        until(label + " playback", 15000, () -> state() != errorState && position() > 250 && ((Number) get("getDuration")).longValue() > 23000);
        Object actual = get("getMediaPlayer");
        String name = actual.getClass().getName();
        require(engine == 3 ? name.equals("com.koreplay.player.mpv.MpvPlayer") : name.contains(engine == 1 ? "Ijk" : "Exo"),
                label + "_actual_player", name);
        require(((Boolean) get("isPlaying")).booleanValue(), label + "_is_playing");
        int[] size = (int[]) get("getVideoSize");
        require(size.length >= 2 && size[0] == 640 && size[1] == 360, label + "_video_dimensions", size[0], size[1]);
        emit("playback_ready", "label", label, "engine", engine, "actualPlayer", name,
                "positionMs", position(), "durationMs", get("getDuration"));
    }

    private void nativeMappings(String label) throws Exception {
        JSONObject expected;
        try (InputStream input = getContext().getAssets().open("native-hashes.json")) {
            ByteArrayOutputStream bytes = new ByteArrayOutputStream();
            byte[] buffer = new byte[4096];
            for (int read; (read = input.read(buffer)) >= 0;) if (read > 0) bytes.write(buffer, 0, read);
            expected = new JSONObject(bytes.toString("UTF-8"));
        }
        Set<String> paths = new LinkedHashSet<>();
        try (BufferedReader maps = new BufferedReader(new FileReader("/proc/self/maps"))) {
            for (String line; (line = maps.readLine()) != null;) {
                int start = line.indexOf('/');
                if (start >= 0) paths.add(line.substring(start).trim());
            }
        }
        JSONObject observed = new JSONObject();
        for (String path : paths) {
            File file = new File(path);
            String name = file.getName();
            if (expected.has(name)) {
                String digest;
                try (InputStream input = new FileInputStream(file)) { digest = sha(input); }
                require(digest.equals(expected.getString(name)), label + "_mapped_" + name, path, digest);
                observed.put(name, new JSONObject().put("path", path).put("sha256", digest));
            } else if (name.equals("libplayer.so") || name.equals("libijkffmpeg.so") || name.equals("libavcodec.so")) {
                observed.put(name, new JSONObject().put("path", path));
            }
        }
        for (java.util.Iterator<String> names = expected.keys(); names.hasNext();) {
            String name = names.next();
            require(observed.has(name), label + "_library_present_" + name);
        }
        emit("native_mappings", "label", label, "libraries", observed);
    }

    private void screenshot() throws Exception {
        Bitmap image = getUiAutomation(1).takeScreenshot();
        if (image == null) throw new AssertionError("No screenshot returned");
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        if (!image.compress(Bitmap.CompressFormat.PNG, 100, output)) throw new AssertionError("PNG encoding failed");
        emit("screenshot", "width", image.getWidth(), "height", image.getHeight(),
                "base64", Base64.encodeToString(output.toByteArray(), Base64.NO_WRAP));
        image.recycle();
    }

    private void mpvControls() throws Exception {
        main(() -> call(video, "pause", new Class<?>[0]));
        until("pause", 3000, () -> !((Boolean) get("isPlaying")));
        SystemClock.sleep(150);
        long before = position();
        SystemClock.sleep(600);
        require(Math.abs(position() - before) <= 250, "mpv_pause_holds", before, position());
        main(() -> call(video, "start", new Class<?>[0]));
        final long resumeFrom = before;
        until("resume advances", 4000, () -> position() > resumeFrom + 250);
        require(true, "mpv_resume");
        main(() -> call(video, "seekTo", new Class<?>[]{long.class}, 10000L));
        until("seek to ten seconds", 5000, () -> position() >= 9500 && position() <= 13000);
        require(true, "mpv_seek", position());
        main(() -> call(video, "setSpeed", new Class<?>[]{float.class}, 1.5f));
        until("speed readback", 3000, () -> Math.abs(((Number) get("getSpeed")).floatValue() - 1.5f) < 0.01f);
        before = position();
        long wall = SystemClock.elapsedRealtime();
        SystemClock.sleep(1000);
        long delta = position() - before;
        require(delta >= 600 && delta < 2500, "mpv_speed_progress", delta, SystemClock.elapsedRealtime() - wall, get("getSpeed"));
        main(() -> call(video, "setSpeed", new Class<?>[]{float.class}, 1.0f));
        main(() -> call(video, "seekTo", new Class<?>[]{long.class}, 23000L));
        until("normal EOF callback", 6000, () -> state() == completeState);
        require(true, "mpv_normal_eof", state());
    }

    private String subtitleAsset(String name) throws Exception {
        File file = new File(getTargetContext().getCacheDir(), "kore-subtitle-check-" + name);
        try (InputStream input = getContext().getAssets().open(name); FileOutputStream output = new FileOutputStream(file)) {
            byte[] bytes = new byte[65536];
            for (int n; (n = input.read(bytes)) >= 0;) if (n > 0) output.write(bytes, 0, n);
        }
        return file.getAbsolutePath();
    }

    private java.util.List<?> subtitleTracks(Object player) throws Exception {
        Object info = main(() -> call(player, "getTrackInfo", new Class<?>[0]));
        return (java.util.List<?>) call(info, "getSubtitle", new Class<?>[0]);
    }

    private void playerCall(Object player, String method, Class<?>[] types, Object... values) throws Exception {
        main(() -> call(player, method, types, values));
    }

    private void subtitleScreenshot(String label) throws Exception {
        emit("screenshot_label", "label", label);
        screenshot();
    }

    private void runSubtitleTests() throws Exception {
        String media = subtitleAsset("subtitle-fixture.mkv");
        String external = subtitleAsset("primary.srt");
        open(3, media);
        ready(3, "subtitle_internal");
        Object player = get("getMediaPlayer");
        playerCall(player, "setLooping", new Class<?>[]{boolean.class}, true);
        until("three internal subtitle tracks", 5000, () -> subtitleTracks(player).size() == 3);
        java.util.List<?> subs = subtitleTracks(player);
        int primary = trackInfoId(subs.get(0)), secondary = trackInfoId(subs.get(1)), ass = trackInfoId(subs.get(2));
        org.json.JSONArray listed = new org.json.JSONArray();
        for (Object bean : subs) listed.put(new JSONObject().put("id", trackInfoId(bean))
                .put("name", bean.getClass().getField("name").get(bean))
                .put("language", bean.getClass().getField("language").get(bean)));
        emit("subtitle_tracks", "entries", listed);
        require(true, "three_internal_subtitle_tracks", listed);
        playerCall(player, "selectTrack", new Class<?>[]{int.class,int.class}, 3, primary);
        playerCall(player, "setSubtitleEnabled", new Class<?>[]{boolean.class}, true);
        playerCall(player, "seekTo", new Class<?>[]{long.class}, 3000L);
        until("Chinese subtitle text", 5000, () -> {
            String text = mpvProperty("sub-text"); return text != null && text.contains("中文字幕");
        });
        require(Integer.toString(primary).equals(mpvProperty("sid")), "primary_sid_confirmed", mpvProperty("sid"));
        playerCall(player, "pause", new Class<?>[0]);
        playerCall(player, "selectSecondarySubtitle", new Class<?>[]{int.class}, secondary);
        until("secondary sid", 5000, () -> Integer.toString(secondary).equals(mpvProperty("secondary-sid")));
        until("English secondary text", 5000, () -> {
            String text = mpvProperty("secondary-sub-text"); return text != null && text.contains("SECONDARY");
        });
        require(true, "dual_subtitle_text", mpvProperty("sub-text"), mpvProperty("secondary-sub-text"));
        subtitleScreenshot("dual-original");
        playerCall(player, "setSubtitleEnabled", new Class<?>[]{boolean.class}, false);
        until("subtitle hidden", 3000, () -> "no".equals(mpvProperty("sub-visibility")));
        require("no".equals(mpvProperty("secondary-sub-visibility")), "both_subtitle_layers_hidden");
        playerCall(player, "setSubtitleEnabled", new Class<?>[]{boolean.class}, true);
        until("subtitle shown", 3000, () -> "yes".equals(mpvProperty("sub-visibility")));
        require(Integer.toString(primary).equals(mpvProperty("sid")), "toggle_preserves_primary");
        playerCall(player, "setSubtitleDelay", new Class<?>[]{long.class}, 1250L);
        until("positive subtitle delay", 3000, () -> Math.abs(Double.parseDouble(mpvProperty("sub-delay"))-1.25)<0.001);
        require(true, "delay_milliseconds_to_seconds");
        playerCall(player, "setSubtitleDelay", new Class<?>[]{long.class}, -500L);
        until("negative subtitle delay", 3000, () -> Math.abs(Double.parseDouble(mpvProperty("sub-delay"))+0.5)<0.001);
        playerCall(player, "setSubtitleDelay", new Class<?>[]{long.class}, 0L);
        playerCall(player, "setSubtitleStyle", new Class<?>[]{float.class,int.class,float.class,float.class}, 28f, 0xffffff00, 2f, 20f);
        until("yellow subtitle color", 3000, () -> "#FFFFFF00".equalsIgnoreCase(mpvProperty("sub-color")));
        require("force".equals(mpvProperty("sub-ass-override")), "style_override_applied");
        require(Math.abs(Double.parseDouble(mpvProperty("sub-pos"))-80)<0.01, "subtitle_offset_percent", mpvProperty("sub-pos"));
        subtitleScreenshot("dual-styled-yellow");
        playerCall(player, "setSubtitleFont", new Class<?>[]{String.class}, "sans-serif");
        until("font family applied", 3000, () -> "sans-serif".equals(mpvProperty("sub-font")));
        require(true, "subtitle_font_family_applied");
        playerCall(player, "clearSubtitleStyle", new Class<?>[0]);
        until("restore ASS original style", 3000, () -> "no".equals(mpvProperty("sub-ass-override")));
        playerCall(player, "selectSecondarySubtitle", new Class<?>[]{int.class}, -1);
        playerCall(player, "selectTrack", new Class<?>[]{int.class,int.class}, 3, ass);
        until("ASS track text", 5000, () -> { String text=mpvProperty("sub-text");return text!=null && text.contains("GREEN TOP"); });
        subtitleScreenshot("ass-original-green-top");
        require(true, "ass_original_style_restored");
        playerCall(player, "selectTrack", new Class<?>[]{int.class,int.class}, 3, -1);
        until("primary disabled", 3000, () -> "no".equals(mpvProperty("sid")));
        require(true, "primary_track_off");
        playerCall(player, "setSubtitlePath", new Class<?>[]{String.class}, external);
        until("external path attached", 5000, () -> subtitleTracks(player).size()==4 && mpvProperty("sub-text")!=null);
        require(true, "external_file_added");
        playerCall(player, "setSubtitlePath", new Class<?>[]{String.class}, external);
        playerCall(player, "setSubtitlePath", new Class<?>[]{String.class}, external);
        SystemClock.sleep(300);
        require(subtitleTracks(player).size()==4, "external_rebind_deduplicated", subtitleTracks(player).size());
        playerCall(player, "setSubtitlePath", new Class<?>[]{String.class}, "");
        until("external removed", 5000, () -> subtitleTracks(player).size()==3);
        require(true, "external_removed_keeps_internal");
        android.net.Uri contentUri = null;
        try {
            android.content.ContentValues values=new android.content.ContentValues();
            values.put(android.provider.MediaStore.MediaColumns.DISPLAY_NAME,"kore-subtitle-check-"+System.currentTimeMillis()+".srt");
            values.put(android.provider.MediaStore.MediaColumns.MIME_TYPE,"application/x-subrip");
            values.put(android.provider.MediaStore.MediaColumns.RELATIVE_PATH,"Download/KoreOwnSubtitleChecks");
            contentUri=getTargetContext().getContentResolver().insert(android.provider.MediaStore.Downloads.EXTERNAL_CONTENT_URI,values);
            require(contentUri!=null,"content_fixture_created");
            try (InputStream input=new FileInputStream(external);java.io.OutputStream output=getTargetContext().getContentResolver().openOutputStream(contentUri)) {
                byte[] bytes=new byte[4096];for(int n;(n=input.read(bytes))>=0;)if(n>0)output.write(bytes,0,n);
            }
            playerCall(player,"setSubtitlePath",new Class<?>[]{String.class},contentUri.toString());
            until("content subtitle attached",7000,()->subtitleTracks(player).size()==4);
            require(true,"content_uri_imported");
            playerCall(player,"setSubtitlePath",new Class<?>[]{String.class},"");
            until("content subtitle removed",5000,()->subtitleTracks(player).size()==3);
        } finally {
            if(contentUri!=null)getTargetContext().getContentResolver().delete(contentUri,null,null);
        }
        String url=arguments.getString("subtitle_url","");
        if(!url.isEmpty()) {
            playerCall(player,"setSubtitlePath",new Class<?>[]{String.class},url);
            until("HTTP subtitle attached",10000,()->subtitleTracks(player).size()==4);
            require(true,"http_subtitle_imported");
            playerCall(player,"setSubtitlePath",new Class<?>[]{String.class},"");
            until("HTTP subtitle removed",5000,()->subtitleTracks(player).size()==3);
        }
        playerCall(player,"start",new Class<?>[0]);
        playerCall(player,"setSubtitlePath",new Class<?>[]{String.class},external+".missing");
        until("subtitle-only error reported",5000,()->!((String)call(player,"getSubtitleError",new Class<?>[0])).isEmpty());
        require(state()!=errorState && (Boolean)get("isPlaying"),"subtitle_error_keeps_video_playing");
        playerCall(player,"setSubtitlePath",new Class<?>[]{String.class},external);
        until("external restored before episode switch",5000,()->subtitleTracks(player).size()==4);
        playerCall(player,"selectSecondarySubtitle",new Class<?>[]{int.class},secondary);
        playerCall(player,"setSubtitleDelay",new Class<?>[]{long.class},750L);
        until("old episode subtitle state populated",3000,()->Integer.toString(secondary).equals(mpvProperty("secondary-sid"))
                && Math.abs(Double.parseDouble(mpvProperty("sub-delay"))-.75)<.001);
        open(3,fixture);
        ready(3,"subtitle_new_episode");
        Object next=get("getMediaPlayer");
        require(subtitleTracks(next).isEmpty(),"new_episode_has_no_stale_subtitles");
        require("no".equals(mpvProperty("secondary-sid")),"new_episode_clears_secondary");
        require(Math.abs(Double.parseDouble(mpvProperty("sub-delay")))<0.001,"new_episode_resets_delay");
        for(int engine:new int[]{2,1,3}) {open(engine,fixture);ready(engine,"subtitle_regression_engine_"+engine);}
    }

    private void runSubtitleHostTests() throws Exception {
        final Class<?> sessionType = loader.loadClass("com.github.tvbox.osc.mobile.ui.player.PlayerSession");
        final Class<?> kindType = loader.loadClass("com.github.tvbox.osc.mobile.ui.player.TrackKind");
        final Class<?> beanType = loader.loadClass("com.github.tvbox.osc.player.TrackInfoBean");
        final Object kind = kindType.getField("Subtitle").get(null);
        final String media = subtitleAsset("subtitle-fixture.mkv");
        releaseView();
        final Object session = main(() -> sessionType.getConstructor(Context.class).newInstance(activity));
        final View host = (View) main(() -> call(session, "getHost", new Class<?>[0]));
        try {
            main(() -> {
                video = call(session, "getVideoView", new Class<?>[0]);
                call(video, "setProgressManager", new Class<?>[]{loader.loadClass("xyz.doikki.videoplayer.player.ProgressManager")}, new Object[]{null});
                call(video, "setEnableAudioFocus", new Class<?>[]{boolean.class}, false);
                JSONObject config = new JSONObject().put("pl", 3).put("pr", 1).put("sc", 0).put("ijk", "硬解码");
                helperType.getMethod("updateCfg", videoType, JSONObject.class, int.class).invoke(null, video, config, 3);
                overlay.addView(host, new FrameLayout.LayoutParams(-1, -1));
                call(video, "setUrl", new Class<?>[]{String.class}, media);
                call(video, "start", new Class<?>[0]);
                call(video, "setVolume", new Class<?>[]{float.class,float.class}, 0.15f, 0.15f);
                return null;
            });
            ready(3, "subtitle_host_session");
            main(() -> call(session, "bindSubtitle", new Class<?>[0]));
            java.util.List<?> tracks = (java.util.List<?>) main(() -> call(session, "tracks", new Class<?>[]{kindType}, kind));
            require(tracks.size() == 3, "host_reports_internal_subtitles", tracks.size());
            Object primary = tracks.get(0);
            main(() -> call(session, "selectTrack", new Class<?>[]{kindType,beanType}, kind, primary));
            until("host selects primary", 3000, () -> Integer.toString(trackInfoId(primary)).equals(mpvProperty("sid")));
            main(() -> call(session, "setSubtitleDelay", new Class<?>[]{long.class}, -750L));
            until("host routes subtitle delay", 3000, () -> Math.abs(Double.parseDouble(mpvProperty("sub-delay")) + .75) < .001);
            main(() -> call(session, "setSubtitleOn", new Class<?>[]{boolean.class}, false));
            until("host hides subtitles", 3000, () -> "no".equals(mpvProperty("sub-visibility")));
            main(() -> call(session, "setSubtitleOn", new Class<?>[]{boolean.class}, true));
            until("host shows subtitles", 3000, () -> "yes".equals(mpvProperty("sub-visibility")));
            for (String fieldName : new String[]{"subtitleView", "exoSubtitleView"}) {
                java.lang.reflect.Field field = sessionType.getDeclaredField(fieldName);
                field.setAccessible(true);
                int visibility = (Integer) main(() -> ((View)field.get(session)).getVisibility());
                require(visibility == View.GONE, "host_suppresses_overlay_" + fieldName, visibility);
            }
            require(true, "host_select_toggle_delay_dispatch");
            main(() -> {
                Object row = loader.loadClass("com.github.tvbox.osc.mobile.ui.player.MpvSubtitleRow")
                    .getConstructor(sessionType).newInstance(session);
                return call(row, "invoke", new Class<?>[0]);
            });
            SystemClock.sleep(500);
            subtitleScreenshot("host-subtitle-actions-dialog");
            sendKeyDownUpSync(android.view.KeyEvent.KEYCODE_BACK);
            main(() -> call(session, "clearSubtitleOutput", new Class<?>[0]));
            until("host clear resets subtitles", 3000, () -> "no".equals(mpvProperty("sub-visibility"))
                    && Math.abs(Double.parseDouble(mpvProperty("sub-delay"))) < .001);
            require(true, "host_clear_resets_subtitle_state");
        } finally {
            main(() -> {
                call(session, "release", new Class<?>[0]);
                overlay.removeView(host);
                video = null;
                return null;
            });
        }
    }

    private Object mpvWorker(Action action) throws Exception {
        Class<?> type = loader.loadClass("com.koreplay.player.mpv.MpvPlayer");
        java.lang.reflect.Field field = type.getDeclaredField("WORK");
        field.setAccessible(true);
        android.os.Handler worker = (android.os.Handler) field.get(null);
        AtomicReference<Object> result = new AtomicReference<>();
        AtomicReference<Throwable> failure = new AtomicReference<>();
        java.util.concurrent.CountDownLatch done = new java.util.concurrent.CountDownLatch(1);
        worker.post(() -> {
            try { result.set(action.run()); } catch (Throwable problem) { failure.set(problem); }
            finally { done.countDown(); }
        });
        if (!done.await(10, java.util.concurrent.TimeUnit.SECONDS)) throw new AssertionError("MPV worker timed out");
        if (failure.get() != null) throw new RuntimeException(failure.get());
        return result.get();
    }

    private String mpvProperty(String name) throws Exception {
        return (String) mpvWorker(() -> loader.loadClass("is.xyz.mpv.MPVLib")
                .getMethod("getPropertyString", String.class).invoke(null, name));
    }

    private void audioSnapshot(String label) throws Exception {
        JSONObject values = new JSONObject();
        for (String name : new String[]{"audio-codec-name", "audio-codec", "audio-params/format",
                "audio-params/samplerate", "audio-params/channels", "audio-params/hr-channels", "audio-params/channel-count",
                "audio-out-params/format", "audio-out-params/samplerate", "audio-out-params/channels",
                "audio-out-params/hr-channels", "audio-out-params/channel-count", "current-ao", "audio-delay",
                "audio-pitch-correction", "pitch", "speed", "audio-speed-correction", "avsync", "af"}) {
            String value = mpvProperty(name);
            values.put(name, value == null ? JSONObject.NULL : value);
        }
        emit("audio_snapshot", "label", label, "properties", values);
    }

    private void audioOptionProbe() throws Exception {
        Class<?> bridge = loader.loadClass("is.xyz.mpv.MPVLib");
        audioSnapshot("baseline");
        for (String name : new String[]{"audio-delay", "audio-pitch-correction", "pitch", "ao-pcm-file", "ao-pcm-waveheader"}) {
            String value = mpvProperty(name);
            emit("audio_option", "name", name, "value", value == null ? JSONObject.NULL : value,
                    "type", mpvProperty("option-info/" + name + "/type"));
        }
        String delay = mpvProperty("audio-delay");
        try {
            for (String value : new String[]{"0.25", "-0.25", "0"}) {
                int accepted = (Integer) mpvWorker(() -> bridge.getMethod("setOptionString", String.class, String.class)
                        .invoke(null, "audio-delay", value));
                require(accepted >= 0, "native_audio_delay_accepted_" + value, accepted);
                until("native audio delay readback", 3000, () -> Math.abs(Double.parseDouble(mpvProperty("audio-delay")) - Double.parseDouble(value)) < .001);
                emit("audio_delay_readback", "requestedSeconds", value, "confirmedSeconds", mpvProperty("audio-delay"));
            }
            for (float speed : new float[]{1.25f, 1.5f, 2f}) {
                main(() -> call(video, "setSpeed", new Class<?>[]{float.class}, speed));
                until("audio probe speed", 3000, () -> Math.abs(Double.parseDouble(mpvProperty("speed")) - speed) < .01);
                long before = position(), wall = SystemClock.elapsedRealtime();
                SystemClock.sleep(900);
                audioSnapshot("speed_" + speed);
                emit("audio_speed_progress", "speed", speed, "mediaMs", position()-before,
                        "wallMs", SystemClock.elapsedRealtime()-wall, "physicalPitchWitness", false);
            }
        } finally {
            main(() -> call(video, "setSpeed", new Class<?>[]{float.class}, 1f));
            if (delay != null) mpvWorker(() -> bridge.getMethod("setOptionString", String.class, String.class)
                    .invoke(null, "audio-delay", delay));
        }
    }

    private void subtitleOptionProbe() throws Exception {
        Class<?> bridge = loader.loadClass("is.xyz.mpv.MPVLib");
        for (String name : new String[]{"mpv-version", "sub-font-size", "sub-font-size-em", "sub-scale",
                "sub-color", "sub-outline-color", "sub-border-color", "sub-outline-size", "sub-border-size",
                "sub-pos", "sub-margin-y", "sub-delay", "sub-visibility", "secondary-sub-visibility",
                "sub-ass-override", "sub-ass-style-overrides", "sub-font", "sub-fonts-dir", "secondary-sid",
                "secondary-sub-pos", "sub-use-margins", "sub-ass-force-margins"}) {
            String value = mpvProperty(name);
            Integer accepted = null;
            if (value != null && !name.equals("mpv-version")) {
                accepted = (Integer) mpvWorker(() -> bridge.getMethod("setOptionString", String.class, String.class)
                        .invoke(null, name, value));
            }
            emit("subtitle_option", "name", name, "value", value == null ? JSONObject.NULL : value,
                    "sameValueSetResult", accepted == null ? JSONObject.NULL : accepted,
                    "type", mpvProperty("option-info/" + name + "/type"));
        }
    }

    @Override public void onStart() {
        super.onStart();
        runId = arguments.getString("run_id", "kore-mpv-check");
        boolean passed = false;
        String error = "";
        try {
            int rounds = Integer.parseInt(arguments.getString("rounds", "1"));
            int cycles = Integer.parseInt(arguments.getString("cycles", "2"));
            decoderModes = Boolean.parseBoolean(arguments.getString("decoder_modes", "false"));
            if (rounds < 1 || rounds > 5 || cycles < 0 || cycles > 10) throw new AssertionError("Invalid test bounds");
            prepare();
            if (decoderModes) prepareDecoderPreferences();
            if (Boolean.parseBoolean(arguments.getString("audio_options", "false"))) {
                open(3, fixture);
                ready(3, "audio_options");
                audioOptionProbe();
                passed = true;
            } else if (Boolean.parseBoolean(arguments.getString("subtitle_options", "false"))) {
                open(3, fixture);
                ready(3, "subtitle_options");
                subtitleOptionProbe();
                passed = true;
            } else if (Boolean.parseBoolean(arguments.getString("subtitle_host", "false"))) {
                runSubtitleHostTests();
                passed = true;
            } else if (Boolean.parseBoolean(arguments.getString("subtitle_tests", "false"))) {
                runSubtitleTests();
                passed = true;
            } else {
            int[] order = {2, 3, 1, 3};
            for (int round = 1; round <= rounds; round++) {
                    for (int index = 0; index < order.length; index++) {
                        int engine = order[index];
                        String label = "switch_" + round + "_" + index;
                        open(engine, fixture);
                        ready(engine, label);
                        if (round == 1 && (index == 1 || index == 3)) nativeMappings(label);
                        if (round == 1 && index == 1) {
                            screenshot();
                            if (Boolean.parseBoolean(arguments.getString("controls", "true"))) mpvControls();
                        }
                    }
                    emit("switch_round_pass", "round", round);
                }
                open(3, fixture + ".missing");
                until("expected missing-file error", 6000, () -> state() == errorState);
                require(true, "mpv_missing_file_error");
                open(3, fixture);
                ready(3, "error_recovery");
                for (int cycle = 1; cycle <= cycles; cycle++) {
                    open(3, fixture);
                    ready(3, "recreate_" + cycle);
                    emit("cycle_pass", "index", cycle);
                }
                releaseView();
            if (decoderModes) runDecoderModes();
            // Grace for log capture; shutdown completion is independently checked in native logs.
            SystemClock.sleep(1500);
            passed = true;
            }
        } catch (Throwable problem) {
            error = problem.toString();
            try { emit("failure", "error", error, "stackTrace", android.util.Log.getStackTraceString(problem)); } catch (Exception ignored) { }
        } finally {
            try { clearActivityLifecycleObserver(); } catch (Exception ignored) { }
            try { releaseView(); } catch (Exception ignored) { }
            if (!restoreDecoderPreferences()) {
                passed = false;
                if (error.length() == 0) error = "Preference restoration failed";
            }
            try {
                main(() -> { if (overlay != null && overlay.getParent() instanceof ViewGroup) ((ViewGroup) overlay.getParent()).removeView(overlay); return null; });
            } catch (Exception ignored) { }
            Bundle result = new Bundle();
            result.putBoolean("allPassed", passed);
            result.putInt("assertions", assertions);
            result.putString("error", error);
            result.putString("runId", runId);
            try { emit("summary", "allPassed", passed, "assertions", assertions, "error", error); } catch (Exception ignored) { }
            finish(passed ? Activity.RESULT_OK : Activity.RESULT_CANCELED, result);
        }
    }
}
