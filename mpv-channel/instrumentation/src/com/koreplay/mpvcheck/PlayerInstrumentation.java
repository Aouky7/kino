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
