package com.koreplay.player.mpv;

import android.content.Context;
import android.content.res.AssetFileDescriptor;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.Looper;
import android.util.Log;
import android.view.Surface;
import android.view.SurfaceHolder;

import com.github.tvbox.osc.player.TrackInfo;
import com.github.tvbox.osc.player.TrackInfoBean;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.atomic.AtomicLong;

import is.xyz.mpv.MPVLib;
import xyz.doikki.videoplayer.player.AbstractPlayer;

/** Doikki adapter for the process-wide, single-session MPV runtime 1.1.4 bridge. */
public final class MpvPlayer extends AbstractPlayer {
    private static final String TAG = "KoreMPV";
    private static final Handler MAIN = new Handler(Looper.getMainLooper());
    private static final Handler WORK;
    // All native ownership and calls live on WORK, including calls from different players.
    private static Session active;
    private static Request pending;
    private static long nextSession;
    static {
        HandlerThread thread = new HandlerThread("KoreMPV");
        thread.start();
        WORK = new Handler(thread.getLooper());
    }

    private final Context context;
    private final AtomicLong lifecycle = new AtomicLong();
    private volatile Object callbackToken;
    private volatile boolean released;
    private volatile long positionMs;
    private volatile long durationMs;
    private volatile long tcpSpeed;
    private volatile int bufferedPercent;
    private volatile float speed = 1f;
    private volatile boolean playing;
    private volatile boolean seekable;
    private volatile TrackSnapshot tracks = TrackSnapshot.EMPTY;
    private volatile TracksListener tracksListener;
    private volatile DecoderSnapshot decoder = DecoderSnapshot.EMPTY;
    private static final String DECODER_PREFS = "kore_mpv_decoder";
    private static final String VIDEO_MODE = "video_mode";

    public static int getVideoDecodeMode(Context context) {
        try {
            int mode = context.getSharedPreferences(DECODER_PREFS, Context.MODE_PRIVATE).getInt(VIDEO_MODE, 0);
            return mode >= 0 && mode <= 2 ? mode : 0;
        } catch (ClassCastException invalidPreference) { return 0; }
    }

    public static void setVideoDecodeMode(Context context, int mode) {
        if (mode < 0 || mode > 2) throw new IllegalArgumentException("MPV decode mode must be 0..2");
        context.getSharedPreferences(DECODER_PREFS, Context.MODE_PRIVATE).edit().putInt(VIDEO_MODE, mode).apply();
    }

    /** UI getters only read immutable snapshots; native queries stay on WORK. */
    public String getDecoderInfo() { return currentDecoder().info(); }
    public String getHwdecCurrent() { return currentDecoder().hwdec; }
    public String getVideoDecoder() { return currentDecoder().videoDecoder; }
    public String getVideoOutput() { return currentDecoder().videoOutput; }

    // These fields are used only on WORK.
    private Surface surface;
    private String source;
    private String headerFields = "";
    private String sourceError;
    private boolean playWhenReady = true;
    private boolean looping;
    private float volume = 100f;
    private long pendingSeek = -1;

    public MpvPlayer(Context context) {
        Context app = context.getApplicationContext();
        this.context = app == null ? context : app;
    }

    @Override public void initPlayer() { released = false; }
    @Override public void setOptions() { /* Applied before native init in Session.start(). */ }
    @Override public boolean keepRenderViewOnReset() { return true; }
    @Override public long getCurrentPosition() { return positionMs; }
    @Override public long getDuration() { return durationMs; }
    @Override public long getTcpSpeed() { return tcpSpeed; }
    @Override public int getBufferedPercentage() { return bufferedPercent; }
    @Override public float getSpeed() { return speed; }
    @Override public boolean isPlaying() { return playing; }
    @Override public boolean isSeekable() { return seekable && !isLive(); }

    /** Returns a copy: host/UI mutation never changes the WORK-owned snapshot. */
    public TrackInfo getTrackInfo() {
        TrackSnapshot snapshot = tracks;
        TrackInfo result = new TrackInfo();
        if (snapshot.session == null || snapshot.session.stopping || !snapshot.session.request.valid()) return result;
        for (Track track : snapshot.entries) {
            TrackInfoBean bean = new TrackInfoBean();
            bean.index = bean.trackId = track.id;
            bean.renderId = track.kind;
            bean.name = track.name;
            bean.language = track.language;
            bean.selected = track.selected;
            if (track.kind == 1) result.addAudio(bean);
            else result.addVideo(bean);
        }
        return result;
    }

    public void selectTrack(int kind, int mpvId) {
        TrackSnapshot expected = tracks;
        if ((kind != 1 && kind != 2) || !expected.contains(kind, mpvId)) return;
        WORK.post(() -> {
            Session owner = expected.session;
            if (owner != null && active == owner && owner.valid()) owner.selectTrack(kind, mpvId);
        });
    }

    public void setOnTracksChangedListener(Runnable listener) {
        tracksListener = listener == null || released ? null : new TracksListener(listener);
    }

    @Override public void setDataSource(String path, Map<String, String> headers) {
        Map<String, String> copy = headers == null ? null : new LinkedHashMap<>(headers);
        post(() -> {
            source = path;
            sourceError = null;
            try { headerFields = encodeHeaders(copy); }
            catch (IllegalArgumentException error) { sourceError = error.getMessage(); }
        });
    }

    @Override public void setDataSource(AssetFileDescriptor descriptor) {
        post(() -> {
            source = null;
            sourceError = "AssetFileDescriptor requires a separate bounded stream adapter";
        });
    }

    @Override public void prepareAsync() {
        if (released) return;
        long epoch = lifecycle.get();
        Object token = new Object();
        callbackToken = token;
        clearPlaybackCache();
        post(() -> {
            if (callbackToken != token) return;
            if (sourceError != null || source == null || source.trim().isEmpty() || source.indexOf('\0') >= 0) {
                if (pending != null && pending.player == this) pending = null;
                if (active != null && active.request.player == this) active.stop();
                error(epoch, token, sourceError == null ? "Empty or invalid data source" : sourceError);
                return;
            }
            Request request = new Request(this, epoch, token, source, headerFields, getStartPosition());
            if (active != null && active.shutdownFailed) {
                error(epoch, token, "Previous native shutdown has not completed");
                return;
            }
            pending = request;
            if (active != null) active.stop();
            drain();
        });
    }

    @Override public void start() {
        post(() -> {
            playWhenReady = true;
            if (ownsSession()) {
                if (active.completed) {
                    pendingSeek = 0;
                    prepareAsync();
                    return;
                }
                active.command("set", "pause", "no");
            }
        });
    }

    @Override public void pause() {
        post(() -> {
            playWhenReady = false;
            playing = false;
            if (ownsSession()) active.command("set", "pause", "yes");
        });
    }

    @Override public void seekTo(long position) {
        post(() -> {
            pendingSeek = Math.max(0, position);
            if (ownsSession() && active.loaded) active.applySeek();
        });
    }

    @Override public void setSpeed(float value) {
        post(() -> {
            if (Float.isNaN(value) || Float.isInfinite(value) || value <= 0) {
                throw new IllegalArgumentException("Playback speed must be positive and finite");
            }
            speed = value;
            if (ownsSession()) active.command("set", "speed", Float.toString(value));
        });
    }

    @Override public void setVolume(float left, float right) {
        post(() -> {
            if (Float.isNaN(left) || Float.isNaN(right)) throw new IllegalArgumentException("Invalid volume");
            volume = (clampVolume(left) + clampVolume(right)) * 50f;
            if (ownsSession()) active.command("set", "volume", Float.toString(volume));
        });
    }

    @Override public void setLooping(boolean value) {
        post(() -> {
            looping = value;
            if (ownsSession()) active.command("set", "loop-file", value ? "inf" : "no");
        });
    }

    @Override public void setDisplay(SurfaceHolder holder) {
        setSurface(holder == null ? null : holder.getSurface());
    }

    @Override public void setSurface(Surface value) {
        post(() -> {
            surface = value;
            if (ownsSession()) active.updateSurface();
            drain();
        });
    }

    @Override public void reset() { dispose(false); }
    @Override public void release() { dispose(true); }

    private void dispose(boolean permanent) {
        lifecycle.incrementAndGet();
        callbackToken = null;
        tracksListener = null;
        released = permanent;
        clearPlaybackCache();
        WORK.post(() -> {
            if (pending != null && pending.player == this) pending = null;
            if (active != null && active.request.player == this) active.stop();
            source = null;
            sourceError = null;
            headerFields = "";
            pendingSeek = -1;
            playWhenReady = true;
            if (permanent) surface = null;
        });
    }

    private void clearPlaybackCache() {
        positionMs = durationMs = tcpSpeed = 0;
        bufferedPercent = 0;
        playing = seekable = false;
        tracks = TrackSnapshot.EMPTY;
        decoder = DecoderSnapshot.EMPTY;
    }

    private boolean ownsSession() {
        return active != null && active.request.player == this && active.valid();
    }

    private void post(Runnable action) {
        long epoch = lifecycle.get();
        WORK.post(() -> {
            if (released || lifecycle.get() != epoch) return;
            try { action.run(); }
            catch (RuntimeException | LinkageError error) {
                error(epoch, callbackToken, error.toString());
                if (active != null && active.request.player == this) active.stop();
            }
        });
    }

    private void error(long epoch, Object token, String message) {
        playing = false;
        Log.e(TAG, "player_error " + message);
        notify(epoch, token, null, PlayerEventListener::onError);
    }

    private interface Notification { void deliver(PlayerEventListener listener); }

    private void notify(long epoch, Object token, Session session, Notification notification) {
        MAIN.post(() -> {
            if (released || lifecycle.get() != epoch || token != callbackToken
                    || (session != null && session.stopping)) return;
            PlayerEventListener listener = mPlayerEventListener;
            if (listener != null) notification.deliver(listener);
        });
    }

    private static float clampVolume(float value) { return Math.max(0f, Math.min(1f, value)); }
    private static long millis(double seconds) {
        if (Double.isNaN(seconds) || seconds <= 0) return 0;
        return seconds >= Long.MAX_VALUE / 1000.0 ? Long.MAX_VALUE : Math.round(seconds * 1000.0);
    }

    private static String encodeHeaders(Map<String, String> headers) {
        if (headers == null || headers.isEmpty()) return "";
        StringBuilder result = new StringBuilder();
        for (Map.Entry<String, String> entry : headers.entrySet()) {
            String name = entry.getKey(), value = entry.getValue();
            if (name == null || !name.matches("[!#$%&'*+.^_`|~a-zA-Z0-9-]+") || value == null
                    || value.indexOf('\r') >= 0 || value.indexOf('\n') >= 0 || value.indexOf('\0') >= 0) {
                throw new IllegalArgumentException("Invalid HTTP header");
            }
            if (result.length() != 0) result.append(',');
            result.append((name + ": " + value).replace("\\", "\\\\").replace(",", "\\,"));
            if (result.length() > 65536) throw new IllegalArgumentException("HTTP headers exceed 64 KiB");
        }
        return result.toString();
    }

    private static final class TracksListener {
        final Runnable callback;
        TracksListener(Runnable callback) { this.callback = callback; }
    }

    private static final class Track {
        final int kind, id;
        final String name, language;
        final boolean selected;
        Track(int kind, int id, String name, String language, boolean selected) {
            this.kind = kind; this.id = id; this.name = name; this.language = language; this.selected = selected;
        }
        boolean same(Track other) {
            return kind == other.kind && id == other.id && selected == other.selected
                    && name.equals(other.name) && language.equals(other.language);
        }
    }

    private static final class TrackSnapshot {
        static final TrackSnapshot EMPTY = new TrackSnapshot(null, new Track[0]);
        final Session session;
        final Track[] entries;
        TrackSnapshot(Session session, Track[] entries) { this.session = session; this.entries = entries; }
        boolean contains(int kind, int id) {
            if (id <= 0) return false;
            for (Track track : entries) if (track.kind == kind && track.id == id) return true;
            return false;
        }
        boolean same(TrackSnapshot other) {
            if (session != other.session || entries.length != other.entries.length) return false;
            for (int i = 0; i < entries.length; i++) if (!entries[i].same(other.entries[i])) return false;
            return true;
        }
    }

    private static final class DecoderSnapshot {
        static final DecoderSnapshot EMPTY = new DecoderSnapshot(null, 0, "", "", "");
        final Session session;
        final int requestedMode;
        final String hwdec, videoDecoder, videoOutput;
        DecoderSnapshot(Session session, int requestedMode, String hwdec, String videoDecoder, String videoOutput) {
            this.session = session; this.requestedMode = requestedMode;
            this.hwdec = cleanDecoderValue(hwdec); this.videoDecoder = cleanDecoderValue(videoDecoder);
            this.videoOutput = cleanDecoderValue(videoOutput);
        }
        String info() {
            String requested = requestedMode == 1 ? "硬件" : requestedMode == 2 ? "FFmpeg 软件" : "自动";
            String actual = hwdec.isEmpty() ? "待确认" : "no".equalsIgnoreCase(hwdec) ? "FFmpeg 软件解码" : "硬件解码（" + hwdec + "）";
            StringBuilder text = new StringBuilder("请求：").append(requested).append("；实际：").append(actual);
            if (!videoDecoder.isEmpty()) text.append("；编码：").append(videoDecoder);
            if (!videoOutput.isEmpty()) text.append("；输出：").append(videoOutput);
            return text.toString();
        }
    }

    private static String cleanDecoderValue(String value) {
        if (value == null) return "";
        String clean = value.substring(0, Math.min(value.length(), 128)).replaceAll("[\\p{Cntrl}]", " ").trim();
        return clean;
    }

    private DecoderSnapshot currentDecoder() {
        DecoderSnapshot value = decoder;
        Session owner = value.session;
        return owner == null || owner.stopping || !owner.request.valid()
                ? new DecoderSnapshot(null, getVideoDecodeMode(context), "", "", "") : value;
    }


    private void publishTracks(TrackSnapshot snapshot) {
        if (tracks.same(snapshot)) return;
        tracks = snapshot;
        TracksListener expected = tracksListener;
        if (expected == null) return;
        MAIN.post(() -> {
            Session owner = snapshot.session;
            if (tracksListener != expected || tracks != snapshot || owner == null
                    || owner.stopping || !owner.request.valid()) return;
            try { expected.callback.run(); }
            catch (RuntimeException error) { Log.w(TAG, "tracks_listener_failed", error); }
        });
    }

    private static final class Request {
        final MpvPlayer player;
        final long epoch;
        final Object token;
        final String source, headers;
        final long startMs;
        final int decoderMode;
        Request(MpvPlayer player, long epoch, Object token, String source, String headers, long startMs) {
            this.player = player; this.epoch = epoch; this.token = token;
            this.source = source; this.headers = headers; this.startMs = startMs;
            this.decoderMode = getVideoDecodeMode(player.context);
        }
        boolean valid() {
            return !player.released && player.lifecycle.get() == epoch && player.callbackToken == token;
        }
    }

    private static void drain() {
        if (active != null || pending == null) return;
        if (!pending.valid()) { pending = null; return; }
        Surface surface = pending.player.surface;
        if (surface == null || !surface.isValid()) return;
        Request request = pending;
        pending = null;
        active = new Session(request);
        active.start();
    }

    private static final class Session implements MPVLib.Listener {
        final Request request;
        final long id = ++nextSession;
        private boolean created, initialized, loaded, completed, failed, buffering, rendering;
        private boolean paused = true;
        private volatile boolean stopping;
        private boolean shutdownFailed;
        private Surface attached;
        private long commandId;
        private int width, height, rotation;
        private double cacheTime;
        private String hwdecCurrent = "", videoDecoder = "", videoOutput = "";
        private static final int MAX_TRACKS = 128;
        private final Set<Long> trackCommands = new HashSet<>();
        private boolean tracksRefreshQueued;

        Session(Request request) { this.request = request; publishDecoder(); }
        boolean valid() { return active == this && !stopping && !failed && request.valid(); }

        void publishDecoder() {
            request.player.decoder = new DecoderSnapshot(this, request.decoderMode, hwdecCurrent, videoDecoder, videoOutput);
        }
        void setDecoderProperty(String name, String value) {
            String clean = cleanDecoderValue(value);
            if ("hwdec-current".equals(name)) hwdecCurrent = clean;
            else if ("video-codec-name".equals(name)) videoDecoder = clean;
            else if ("current-vo".equals(name)) videoOutput = clean;
            else return;
            publishDecoder();
        }
        void refreshDecoder() {
            if (!valid() || !loaded) return;
            try {
                String value = MPVLib.getPropertyString("hwdec-current"); if (value != null) hwdecCurrent = value;
                value = MPVLib.getPropertyString("video-codec-name"); if (value != null) videoDecoder = value;
                value = MPVLib.getPropertyString("current-vo"); if (value != null) videoOutput = value;
                publishDecoder();
            } catch (RuntimeException | LinkageError error) {
                Log.w(TAG, "decoder_query_failed id=" + id, error);
            }
        }

        void start() {
            try {
                MPVLib.loadLibraries();
                MPVLib.setListener(this);
                MPVLib.create(request.player.context);
                created = true;
                Log.i(TAG, "session_created id=" + id);
                option("config", "no"); option("terminal", "no"); option("msg-level", "all=warn");
                option("idle", "yes"); option("keep-open", "no"); option("vo", "gpu");
                option("gpu-context", "android"); option("gpu-api", "opengl");
                option("ao", "audiotrack");
                option("hwdec", request.decoderMode == 0 ? "auto" : request.decoderMode == 1 ? "mediacodec" : "no");
                option("hwdec-software-fallback", request.decoderMode == 1 ? "no" : "yes");
                option("pause", "yes");
                option("volume", Float.toString(request.player.volume));
                option("speed", Float.toString(request.player.speed));
                option("loop-file", request.player.looping ? "inf" : "no");
                if (!request.headers.isEmpty()) option("http-header-fields", request.headers);
                MPVLib.init();
                initialized = true;
                updateSurface();
                for (String property : new String[]{"time-pos", "duration", "speed", "demuxer-cache-time", "cache-speed"}) {
                    observe(property, 5);
                }
                for (String property : new String[]{"pause", "paused-for-cache", "seekable"}) observe(property, 3);
                for (String property : new String[]{"width", "height", "video-params/rotate"}) observe(property, 4);
                for (String property : new String[]{"track-list/count", "aid", "vid"}) observe(property, 4);
                observe("track-list", 0);
                for (String property : new String[]{"hwdec-current", "video-codec-name", "current-vo"}) observe(property, 1);
                command("loadfile", request.source, "replace");
            } catch (RuntimeException | LinkageError error) {
                fail(error.toString());
                if (created) stop();
                else finish();
            }
        }

        void option(String name, String value) {
            int result = MPVLib.setOptionString(name, value);
            if (result < 0) throw new IllegalStateException("MPV option " + name + ": " + result);
        }
        void observe(String name, int format) {
            int result = MPVLib.observeProperty(name, format);
            if (result < 0) Log.w(TAG, "observe_failed property=" + name + " code=" + result);
        }
        void command(String... values) {
            if (!valid() || !initialized) return;
            int result = MPVLib.enqueueCommand(++commandId, values);
            if (result < 0) throw new IllegalStateException("MPV command " + values[0] + ": " + result);
        }
        void updateSurface() {
            if (!valid() || !initialized) return;
            Surface next = request.player.surface;
            if (next != null && !next.isValid()) next = null;
            if (next == attached) return;
            if (next == null) MPVLib.detachSurface();
            else if (attached == null) MPVLib.attachSurface(next);
            else MPVLib.replaceSurface(next);
            attached = next;
        }

        void stop() {
            if (active != this || stopping) return;
            stopping = true;
            request.player.playing = false;
            if (initialized && attached != null) {
                try { MPVLib.detachSurface(); }
                catch (RuntimeException | LinkageError error) { Log.w(TAG, "detach_failed id=" + id, error); }
                attached = null;
            }
            try {
                int result = MPVLib.destroy();
                Log.i(TAG, "shutdown_requested id=" + id + " accepted=" + result);
                if (result < 0) {
                    shutdownFailed = true;
                    fail("Native destroy rejected: " + result);
                    failPending();
                } else if (!initialized) {
                    finish();
                    return;
                }
            } catch (RuntimeException | LinkageError error) {
                shutdownFailed = true;
                fail(error.toString());
                failPending();
            }
            // An accepted destroy is asynchronous after init; only event(1) releases ownership.
            WORK.postDelayed(() -> {
                if (active != this || !stopping) return;
                shutdownFailed = true;
                Log.e(TAG, "shutdown_timeout id=" + id);
                fail("Timed out waiting for native event(1)");
                failPending();
            }, 8000);
        }

        void failPending() {
            Request waiting = pending;
            pending = null;
            if (waiting != null && waiting.valid()) {
                waiting.player.error(waiting.epoch, waiting.token, "Previous native shutdown has not completed");
            }
        }
        void finish() {
            if (active != this) return;
            stopping = true;
            boolean hadNative = created;
            created = initialized = false;
            MPVLib.setListener(null);
            active = null;
            Log.i(TAG, (hadNative ? "shutdown_complete id=" : "session_not_created id=") + id);
            drain();
        }
        void fail(String message) {
            if (failed) return;
            failed = true;
            request.player.error(request.epoch, request.token, "session=" + id + " " + message);
        }
        void notify(Notification notification) {
            request.player.notify(request.epoch, request.token, this, notification);
        }
        void callback(Runnable action) {
            WORK.post(() -> {
                if (active != this) return;
                try { action.run(); }
                catch (RuntimeException | LinkageError error) { fail(error.toString()); stop(); }
            });
        }

        @Override public void onEvent(int event) {
            callback(() -> {
                if (event == 1) {
                    if (!stopping) fail("Unexpected native shutdown");
                    finish();
                    return;
                }
                if (!valid()) return;
                if (event == 8) {
                    loaded = true;
                    refreshTracks();
                    sampleMetadata();
                    refreshDecoder();
                    if (request.player.pendingSeek < 0 && request.startMs > 0) request.player.pendingSeek = request.startMs;
                    applySeek();
                    request.player.markStartPositionApplied();
                    notify(PlayerEventListener::onPrepared);
                    command("set", "pause", request.player.playWhenReady ? "no" : "yes");
                    Log.i(TAG, "prepared id=" + id + " durationMs=" + request.player.durationMs);
                } else if (event == 17) {
                    refreshTracksSoon();
                    sampleMetadata();
                } else if (event == 21 && loaded) {
                    refreshTracksSoon();
                    setBuffering(false);
                    if (!rendering && request.player.playWhenReady) {
                        rendering = true;
                        notify(listener -> listener.onInfo(MEDIA_INFO_RENDERING_START, 0));
                        Log.i(TAG, "playback_restart id=" + id);
                    }
                }
            });
        }

        void applySeek() {
            MpvPlayer player = request.player;
            if (player.pendingSeek < 0) return;
            long target = player.pendingSeek;
            player.pendingSeek = -1;
            if (!player.isSeekable()) return;
            if (player.durationMs > 0) target = Math.min(target, Math.max(0, player.durationMs - 1));
            command("seek", Double.toString(target / 1000.0), "absolute+exact");
            completed = false;
            player.positionMs = target;
        }

        private static String displayText(String value, String fallback) {
            if (value == null) return fallback;
            String text = value.substring(0, Math.min(value.length(), 256)).replaceAll("[\\p{Cntrl}]", " ").trim();
            return text.isEmpty() ? fallback : text;
        }

        boolean refreshTracks() {
            if (!valid() || !loaded) return false;
            try {
                Integer count = MPVLib.getPropertyInt("track-list/count");
                int limit = count == null ? 0 : Math.max(0, Math.min(MAX_TRACKS, count));
                Integer audio = MPVLib.getPropertyInt("aid"), video = MPVLib.getPropertyInt("vid");
                List<Track> entries = new ArrayList<>();
                Set<String> seen = new HashSet<>();
                for (int i = 0; i < limit; i++) {
                    String root = "track-list/" + i + "/";
                    String type = MPVLib.getPropertyString(root + "type");
                    int kind = "audio".equals(type) ? 1 : "video".equals(type) ? 2 : 0;
                    if (kind == 0) continue;
                    Integer mpvId = MPVLib.getPropertyInt(root + "id");
                    if (mpvId == null || mpvId <= 0
                            || Boolean.TRUE.equals(MPVLib.getPropertyBoolean(root + "albumart"))
                            || Boolean.TRUE.equals(MPVLib.getPropertyBoolean(root + "image"))
                            || !seen.add(kind + ":" + mpvId)) continue;
                    String title = displayText(MPVLib.getPropertyString(root + "title"),
                            (kind == 1 ? "Audio " : "Video ") + mpvId);
                    String language = displayText(MPVLib.getPropertyString(root + "lang"), "und");
                    Integer chosen = kind == 1 ? audio : video;
                    boolean selected = chosen != null ? chosen.equals(mpvId)
                            : Boolean.TRUE.equals(MPVLib.getPropertyBoolean(root + "selected"));
                    entries.add(new Track(kind, mpvId, title, language, selected));
                }
                request.player.publishTracks(new TrackSnapshot(this, entries.toArray(new Track[0])));
                return true;
            } catch (RuntimeException | LinkageError error) {
                Log.w(TAG, "tracks_query_failed id=" + id, error);
                return false;
            }
        }

        void refreshTracksSoon() {
            if (!loaded || tracksRefreshQueued) return;
            tracksRefreshQueued = true;
            WORK.post(() -> {
                tracksRefreshQueued = false;
                if (valid()) refreshTracks();
            });
        }

        void selectTrack(int kind, int mpvId) {
            if (!valid() || !loaded || !refreshTracks()
                    || !request.player.tracks.contains(kind, mpvId)) return;
            if (trackCommands.size() >= 32) {
                Log.w(TAG, "track_selection_busy id=" + id);
                return;
            }
            long requestId = -(++commandId);
            trackCommands.add(requestId);
            try {
                int result = MPVLib.enqueueCommand(requestId,
                        new String[]{"set", kind == 1 ? "aid" : "vid", Integer.toString(mpvId)});
                if (result < 0) {
                    trackCommands.remove(requestId);
                    Log.w(TAG, "track_selection_rejected id=" + id + " request=" + requestId + " code=" + result);
                }
            } catch (RuntimeException | LinkageError error) {
                // Retain its ID: a late native reply must still be treated as a track-only failure.
                Log.w(TAG, "track_selection_failed id=" + id + " request=" + requestId, error);
            }
        }

        void sampleMetadata() {
            property("duration", MPVLib.getPropertyDouble("duration"));
            Boolean canSeek = MPVLib.getPropertyBoolean("seekable");
            request.player.seekable = canSeek != null ? canSeek : request.player.durationMs > 0;
            Integer w = MPVLib.getPropertyInt("width"), h = MPVLib.getPropertyInt("height");
            if (w != null) property("width", w);
            if (h != null) property("height", h);
        }

        @Override public void onProperty(String name, Object value) {
            callback(() -> { if (valid()) property(name, value); });
        }
        void property(String name, Object value) {
            if ("track-list".equals(name) || "track-list/count".equals(name)
                    || "aid".equals(name) || "vid".equals(name)) {
                refreshTracksSoon();
                return;
            }
            MpvPlayer player = request.player;
            if (value instanceof Number) {
                double number = ((Number) value).doubleValue();
                if (Double.isNaN(number) || Double.isInfinite(number)) return;
                switch (name) {
                    case "time-pos": player.positionMs = millis(number); break;
                    case "duration": player.durationMs = millis(number); break;
                    case "speed": if (number > 0) player.speed = (float) number; break;
                    case "cache-speed": player.tcpSpeed = (long) Math.max(0, number); break;
                    case "demuxer-cache-time": cacheTime = Math.max(0, number); break;
                    case "width": width = (int) number; notifySize(); break;
                    case "height": height = (int) number; notifySize(); break;
                    case "video-params/rotate":
                        int next = (int) number;
                        if (next != rotation) {
                            rotation = next;
                            notify(listener -> listener.onInfo(MEDIA_INFO_VIDEO_ROTATION_CHANGED, next));
                        }
                        break;
                    default: break;
                }
                if (player.durationMs > 0) {
                    double end = Math.max(player.positionMs, cacheTime * 1000.0);
                    player.bufferedPercent = (int) Math.min(100, end * 100 / player.durationMs);
                }
            } else if (value instanceof Boolean) {
                boolean flag = (Boolean) value;
                if ("pause".equals(name)) paused = flag;
                else if ("seekable".equals(name)) player.seekable = flag;
                else if ("paused-for-cache".equals(name) && loaded) setBuffering(flag);
            } else if (value instanceof String) {
                setDecoderProperty(name, (String) value);
            }
            player.playing = loaded && !paused && !completed && !failed && !stopping;
        }
        void notifySize() {
            if (width <= 0 || height <= 0) return;
            int w = width, h = height;
            notify(listener -> listener.onVideoSizeChanged(w, h));
        }
        void setBuffering(boolean value) {
            if (buffering == value) return;
            buffering = value;
            notify(listener -> listener.onInfo(value ? MEDIA_INFO_BUFFERING_START : MEDIA_INFO_BUFFERING_END,
                    request.player.bufferedPercent));
        }
        @Override public void onEndFile(int reason, int error, String message) {
            callback(() -> {
                if (!valid()) return;
                if (error < 0 || reason == 4) { fail("end_file reason=" + reason + " code=" + error); stop(); }
                else if (reason == 0 && !completed && !request.player.looping) {
                    completed = true;
                    request.player.playing = false;
                    notify(PlayerEventListener::onCompletion);
                    Log.i(TAG, "eof id=" + id);
                }
            });
        }
        @Override public void onCommandReply(long requestId, int error, long result) {
            callback(() -> {
                if (!valid()) return;
                if (requestId < 0) {
                    trackCommands.remove(requestId);
                    if (error < 0) Log.w(TAG, "track_selection_reply id=" + id + " request=" + requestId + " code=" + error);
                    refreshTracksSoon();
                    return;
                }
                if (error < 0) { fail("command_reply id=" + requestId + " code=" + error); stop(); }
            });
        }
    }
}
