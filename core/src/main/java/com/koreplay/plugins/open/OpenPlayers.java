package com.koreplay.plugins.open;

import android.content.Context;
import android.util.Base64;
import android.util.Log;

import com.github.tvbox.osc.base.App;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStreamReader;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.zip.GZIPInputStream;

import kotlin.Pair;
import xyz.doikki.videoplayer.player.PlayerFactory;

/**
 * Stable metadata registration for loaded, separately installed player plugins.
 * Lives in :core; app-mobile classes (OpenPluginLoader, CapabilityBootstrap) are only
 * accessed through reflection so :core never depends on :app-mobile at compile time.
 */
public final class OpenPlayers {
    private static final String TAG = "OpenPlayers";
    private static final String MPV_DEFAULT_FACTORY = "com.koreplay.player.mpv.MpvPlayerFactory";
    private static final String CAPABILITY_BOOTSTRAP_CLASS =
            "com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap";
    private static final String OPEN_PLUGIN_LOADER_CLASS =
            "com.koreplay.plugins.open.OpenPluginLoader";

    private static final Map<String, String> failures = new LinkedHashMap<String, String>();
    private static String installedStamp;
    private static List<Registration> installedSnapshot;

    private static volatile Method installedManifestsMethod;
    private static volatile Method hasCapabilityMethod;

    private OpenPlayers() {}

    private static int legacyId(String id) {
        if ("ijk".equals(id)) return 1;
        if ("media3".equals(id)) return 2;
        if ("mpv".equals(id)) return 3;
        return 0;
    }

    private static String legacyName(int id) {
        if (id == 1) return "IJK";
        if (id == 2) return "EXO";
        if (id == 3) return "MPV";
        return null;
    }

    private static void require(boolean valid, String message) {
        if (!valid) throw new IllegalArgumentException(message);
    }

    private static void rethrowFatal(Throwable cause) {
        if (cause instanceof VirtualMachineError) throw (VirtualMachineError) cause;
        if (cause instanceof ThreadDeath) throw (ThreadDeath) cause;
    }

    private static final class Registration {
        final String id, title, factory;
        final int engine, order;

        Registration(JSONObject m) throws JSONException {
            id = m.getString("pluginId");
            int old = legacyId(id);
            String fallbackTitle = old == 0 ? id : legacyName(old);
            String configuredTitle = m.optString("title", fallbackTitle);
            title = configuredTitle.isEmpty() ? fallbackTitle : configuredTitle;
            order = m.optInt("displayOrder", old == 0 ? 100 : old);
            JSONObject p = m.optJSONObject("player");
            require(p != null || old != 0, id + ": player metadata missing");
            Object number = p == null ? Integer.valueOf(old) : p.get("engineId");
            require(number instanceof Integer || number instanceof Long,
                    id + ": player.engineId must be an integer");
            long value = ((Number) number).longValue();
            require(value <= Integer.MAX_VALUE && (old == 0 ? value >= 100 : value == old),
                    id + ": engineId is reserved or changed");
            engine = (int) value;
            String configuredFactory = p == null ? "" : p.optString("factoryClass", "");
            if (configuredFactory.isEmpty() && "mpv".equals(id)) {
                configuredFactory = MPV_DEFAULT_FACTORY;
            }
            factory = configuredFactory;
            if (old == 0) {
                require(factory.matches("[A-Za-z_$][A-Za-z0-9_$]*(\\.[A-Za-z_$][A-Za-z0-9_$]*)+"),
                        id + ": invalid player.factoryClass");
                String descriptor = "L" + factory.replace('.', '/') + ";";
                JSONObject compatibility = m.optJSONObject("compatibility");
                require(compatibility != null, id + ": player compatibility missing");
                Set<String> exports = decodeSymbols(compatibility.getString("exports"));
                boolean ownClass = false, ownCreate = false;
                for (String symbol : exports) {
                    if (symbol.startsWith("C|" + descriptor + "|")) {
                        String[] fields = symbol.split("\\|", -1);
                        ownClass = fields.length >= 5 && (parseFlags(fields[2]) & 1) != 0;
                    }
                    if (symbol.startsWith("M|" + descriptor + "->create()L")) {
                        int separator = symbol.lastIndexOf('|');
                        if (separator > 0 && (parseFlags(symbol.substring(separator + 1)) & 9) == 9)
                            ownCreate = true;
                    }
                }
                require(ownClass && ownCreate,
                        id + ": factory class and public static create must be exported by this plugin");
            }
        }
    }

    private static int parseFlags(String value) {
        try {
            return Integer.parseInt(value.trim());
        } catch (NumberFormatException e) {
            throw new IllegalArgumentException("Invalid symbol flags: " + value);
        }
    }

    /** Self-contained GZIP+Base64 exports symbol decoding (format of PluginCompatibility.symbols). */
    private static Set<String> decodeSymbols(String encoded) {
        require(encoded != null && encoded.length() <= 8 * 1024 * 1024, "插件接口信息过大");
        byte[] compressed;
        try {
            compressed = Base64.decode(encoded, Base64.DEFAULT);
        } catch (IllegalArgumentException e) {
            throw new IllegalArgumentException("Invalid base64 in plugin exports", e);
        }
        Set<String> result = new HashSet<String>();
        long total = 0L;
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(
                new GZIPInputStream(new ByteArrayInputStream(compressed)), "UTF-8"))) {
            String line;
            while ((line = reader.readLine()) != null) {
                total += line.length() + 1;
                require(total <= 64L * 1024 * 1024 && result.size() < 1000000, "插件接口信息过大");
                if (!line.isEmpty()) result.add(line);
            }
        } catch (IOException e) {
            throw new IllegalArgumentException("Invalid plugin exports stream: " + e.getMessage(), e);
        }
        return result;
    }

    private static boolean isPlayer(JSONObject m) {
        return m != null && ("player".equals(m.optString("category")) || legacyId(m.optString("pluginId")) != 0);
    }

    public static void validateRegistration(JSONObject manifest) {
        if (!isPlayer(manifest)) return;
        try {
            new Registration(manifest);
        } catch (JSONException e) {
            throw new IllegalArgumentException("Invalid player metadata: " + e.getMessage(), e);
        }
    }

    public static void validatePair(JSONObject first, JSONObject second) {
        if (!isPlayer(first) || !isPlayer(second)
                || first.optString("pluginId").equals(second.optString("pluginId"))) return;
        try {
            Registration a = new Registration(first), b = new Registration(second);
            require(a.engine != b.engine, "Player engineId " + a.engine + " conflicts: " + a.id + " / " + b.id);
        } catch (JSONException e) {
            throw new IllegalArgumentException("Invalid player metadata: " + e.getMessage(), e);
        }
    }

    private static void failed(String id, String message) {
        synchronized (failures) { failures.put(id, message); }
        Log.e(TAG, id + ": " + message);
    }

    private static String stamp(Context context) {
        File dir = new File(context.getNoBackupFilesDir(), "plugins");
        File[] files = dir.listFiles();
        List<String> entries = new ArrayList<String>();
        if (files != null) for (File file : files) {
            if (file.isFile() && file.getName().endsWith(".koreplugin"))
                entries.add(file.getName() + ":" + file.length() + ":" + file.lastModified());
        }
        Collections.sort(entries);
        return entries.toString();
    }

    private static Method installedManifestsMethod() throws ClassNotFoundException, NoSuchMethodException {
        Method cached = installedManifestsMethod;
        if (cached == null) {
            cached = Class.forName(OPEN_PLUGIN_LOADER_CLASS)
                    .getMethod("installedManifests", Context.class);
            installedManifestsMethod = cached;
        }
        return cached;
    }

    private static Method hasCapabilityMethod() throws ClassNotFoundException, NoSuchMethodException {
        Method cached = hasCapabilityMethod;
        if (cached == null) {
            cached = Class.forName(CAPABILITY_BOOTSTRAP_CLASS)
                    .getMethod("hasCapability", String.class);
            hasCapabilityMethod = cached;
        }
        return cached;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, JSONObject> loadInstalledManifests(Context context) {
        try {
            Object result = installedManifestsMethod().invoke(null, context);
            if (result instanceof Map) return (Map<String, JSONObject>) result;
        } catch (InvocationTargetException e) {
            rethrowFatal(e.getCause());
            Log.e(TAG, "installedManifests failed: " + String.valueOf(e.getCause()));
        } catch (ReflectiveOperationException | LinkageError | SecurityException e) {
            Log.e(TAG, "OpenPluginLoader unavailable: " + e.getClass().getSimpleName());
        }
        return Collections.emptyMap();
    }

    private static boolean hasCapability(String id) {
        try {
            Object result = hasCapabilityMethod().invoke(null, id);
            return Boolean.TRUE.equals(result);
        } catch (InvocationTargetException e) {
            rethrowFatal(e.getCause());
            return false;
        } catch (ReflectiveOperationException | LinkageError | SecurityException e) {
            return false;
        }
    }

    private static synchronized List<Registration> installed() {
        Context context = App.getInstance();
        // Hotfix2: no-UI startup has no App/Context yet; retry after initialization without caching.
        if (context == null) return Collections.emptyList();
        String currentStamp = stamp(context);
        if (installedSnapshot != null && currentStamp.equals(installedStamp)) return installedSnapshot;
        Map<String, JSONObject> manifests = loadInstalledManifests(context);
        synchronized (failures) { failures.clear(); }
        List<Registration> all = new ArrayList<Registration>();
        Map<Integer, String> owners = new HashMap<Integer, String>();
        Set<Integer> conflicts = new HashSet<Integer>();
        for (Map.Entry<String, JSONObject> entry : manifests.entrySet()) {
            if (!isPlayer(entry.getValue())) continue;
            try {
                Registration r = new Registration(entry.getValue());
                String old = owners.put(Integer.valueOf(r.engine), r.id);
                if (old != null && !old.equals(r.id)) {
                    conflicts.add(Integer.valueOf(r.engine));
                    String message = "Player engineId " + r.engine + " conflicts: " + old + " / " + r.id;
                    failed(old, message);
                    failed(r.id, message);
                }
                all.add(r);
            } catch (JSONException e) {
                failed(entry.getKey(), "Invalid player metadata: " + e.getMessage());
            } catch (IllegalArgumentException e) {
                failed(entry.getKey(), e.getMessage());
            }
        }
        List<Registration> accepted = new ArrayList<Registration>();
        for (Registration r : all) if (!conflicts.contains(Integer.valueOf(r.engine))) accepted.add(r);
        installedStamp = currentStamp;
        installedSnapshot = accepted;
        return accepted;
    }

    private static List<Registration> registrations() {
        List<Registration> ready = new ArrayList<Registration>();
        for (Registration r : installed()) if (hasCapability(r.id)) ready.add(r);
        Collections.sort(ready, new Comparator<Registration>() {
            public int compare(Registration a, Registration b) {
                int order = Integer.compare(a.order, b.order);
                return order == 0 ? a.id.compareTo(b.id) : order;
            }
        });
        return ready;
    }

    public static HashMap<Integer, String> playersInfo() {
        HashMap<Integer, String> result = new LinkedHashMap<Integer, String>();
        for (Registration r : registrations()) result.put(Integer.valueOf(r.engine), r.title);
        result.put(Integer.valueOf(10), "MX播放器");
        result.put(Integer.valueOf(11), "Reex播放器");
        result.put(Integer.valueOf(12), "Kodi播放器");
        result.put(Integer.valueOf(13), "附近Koreplay");
        result.put(Integer.valueOf(14), "VLC播放器");
        return result;
    }

    public static List<Pair<Integer, String>> choices() {
        List<Pair<Integer, String>> result = new ArrayList<Pair<Integer, String>>();
        for (Registration r : registrations()) result.add(new Pair<Integer, String>(Integer.valueOf(r.engine), r.title));
        return result;
    }

    public static boolean hasInstalledPlayer() { return !registrations().isEmpty(); }

    public static boolean isAvailable(int engine) {
        for (Registration r : registrations()) if (r.engine == engine) return true;
        return false;
    }

    public static String name(int engine) {
        String old = legacyName(engine);
        if (old != null) return old;
        for (Registration r : registrations()) if (r.engine == engine) return r.title;
        return "播放器 #" + engine;
    }

    public static PlayerFactory createFactory(int engine) {
        Registration selected = null;
        for (Registration r : registrations()) if (r.engine == engine) selected = r;
        if (selected == null) throw new IllegalStateException("Player plugin unavailable: " + engine);
        try {
            require(!selected.factory.isEmpty(), selected.id + ": player.factoryClass is missing");
            Class<?> type = Class.forName(selected.factory, false, OpenPlayers.class.getClassLoader());
            require(PlayerFactory.class.isAssignableFrom(type), selected.id + ": factory must extend PlayerFactory");
            Method create = type.getDeclaredMethod("create");
            require(Modifier.isPublic(type.getModifiers()) && Modifier.isPublic(create.getModifiers())
                    && Modifier.isStatic(create.getModifiers()) && PlayerFactory.class.isAssignableFrom(create.getReturnType()),
                    selected.id + ": factory must declare public static create() returning PlayerFactory");
            Object result = create.invoke(null);
            require(result instanceof PlayerFactory, selected.id + ": factory returned an invalid value");
            return (PlayerFactory) result;
        } catch (InvocationTargetException e) {
            Throwable cause = e.getCause();
            rethrowFatal(cause);
            failed(selected.id, "Player factory failed: " + (cause == null ? e.getClass().getSimpleName() : cause.getClass().getSimpleName()));
            throw new IllegalStateException("Player factory failed: " + selected.id, cause == null ? e : cause);
        } catch (ReflectiveOperationException | LinkageError e) {
            rethrowFatal(e);
            failed(selected.id, "Player factory failed: " + e.getClass().getSimpleName());
            throw new IllegalStateException("Player factory failed: " + selected.id, e);
        } catch (IllegalArgumentException e) {
            failed(selected.id, e.getMessage());
            throw new IllegalStateException(e.getMessage(), e);
        } catch (SecurityException e) {
            failed(selected.id, "Player factory access denied");
            throw new IllegalStateException("Player factory access denied: " + selected.id, e);
        }
    }

    public static Map<String, String> getFailures() {
        synchronized (failures) { return new LinkedHashMap<String, String>(failures); }
    }
}
