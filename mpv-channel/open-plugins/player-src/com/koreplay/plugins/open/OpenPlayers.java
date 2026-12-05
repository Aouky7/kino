package com.koreplay.plugins.open;

import android.content.Context;
import android.util.Log;
import com.github.tvbox.osc.base.App;
import com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap;
import com.github.tvbox.osc.mobile.plugins.manager.PluginCompatibility;
import java.io.File;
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
import kotlin.Pair;
import org.json.JSONException;
import org.json.JSONObject;
import xyz.doikki.videoplayer.player.PlayerFactory;

/** Stable metadata registration for loaded, separately installed player plugins. */
public final class OpenPlayers {
    private static final Map<String, String> failures = new LinkedHashMap<String, String>();
    private static String installedStamp;
    private static List<Registration> installedSnapshot;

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

    private static final class Registration {
        final String id, title, factory;
        final int engine, order;
        Registration(JSONObject m) throws JSONException {
            id = m.getString("pluginId");
            int old = legacyId(id);
            title = m.optString("title", old == 0 ? id : legacyName(old));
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
            factory = p == null ? "" : p.getString("factoryClass");
            if (old == 0) {
                require(factory.matches("[A-Za-z_$][A-Za-z0-9_$]*(\\.[A-Za-z_$][A-Za-z0-9_$]*)+"),
                        id + ": invalid player.factoryClass");
                String descriptor = "L" + factory.replace('.', '/') + ";";
                Set<String> exports = PluginCompatibility.INSTANCE.symbols(
                        m.getJSONObject("compatibility").getString("exports"));
                boolean ownClass = false, ownCreate = false;
                for (String symbol : exports) {
                    if (symbol.startsWith("C|" + descriptor + "|")) {
                        String[] fields = symbol.split("\\|", -1);
                        ownClass = fields.length >= 5 && (Integer.parseInt(fields[2]) & 1) != 0;
                    }
                    if (symbol.startsWith("M|" + descriptor + "->create()L")) {
                        int separator = symbol.lastIndexOf('|');
                        if (separator > 0 && (Integer.parseInt(symbol.substring(separator + 1)) & 9) == 9)
                            ownCreate = true;
                    }
                }
                require(ownClass && ownCreate,
                        id + ": factory class and public static create must be exported by this plugin");
            }
        }
    }

    private static boolean isPlayer(JSONObject m) {
        return "player".equals(m.optString("category")) || legacyId(m.optString("pluginId")) != 0;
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
        Log.e("OpenPlayers", id + ": " + message);
    }

    private static String stamp(Context context) {
        File[] files = new File(context.getNoBackupFilesDir(), "plugins").listFiles();
        List<String> entries = new ArrayList<String>();
        if (files != null) for (File file : files) {
            if (file.isFile() && file.getName().endsWith(".koreplugin"))
                entries.add(file.getName() + ":" + file.length() + ":" + file.lastModified());
        }
        Collections.sort(entries);
        return entries.toString();
    }

    private static synchronized List<Registration> installed() {
        Context context = App.getInstance();
        // No-UI startup has no App yet; retry after initialization without caching.
        if (context == null) return Collections.emptyList();
        String currentStamp = stamp(context);
        if (installedSnapshot != null && currentStamp.equals(installedStamp)) return installedSnapshot;
        Map<String, JSONObject> manifests = OpenPluginLoader.installedManifests(context);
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
        for (Registration r : installed()) if (CapabilityBootstrap.hasCapability(r.id)) ready.add(r);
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
            Class<?> type = Class.forName(selected.factory, false, OpenPlayers.class.getClassLoader());
            require(PlayerFactory.class.isAssignableFrom(type), selected.id + ": factory must extend PlayerFactory");
            Method create = type.getDeclaredMethod("create");
            require(Modifier.isPublic(type.getModifiers()) && Modifier.isPublic(create.getModifiers())
                    && Modifier.isStatic(create.getModifiers()) && PlayerFactory.class.isAssignableFrom(create.getReturnType()),
                    selected.id + ": factory must declare public static create() returning PlayerFactory");
            Object result = create.invoke(null);
            require(result instanceof PlayerFactory, selected.id + ": factory returned an invalid value");
            return (PlayerFactory) result;
        } catch (ReflectiveOperationException e) {
            Throwable cause = e.getCause();
            if (cause instanceof VirtualMachineError) throw (VirtualMachineError) cause;
            if (cause instanceof ThreadDeath) throw (ThreadDeath) cause;
            failed(selected.id, "Player factory failed: " + e.getClass().getSimpleName());
            throw new IllegalStateException("Player factory failed: " + selected.id, e);
        } catch (LinkageError e) {
            failed(selected.id, "Player factory link failed: " + e.getClass().getSimpleName());
            throw new IllegalStateException("Player factory link failed: " + selected.id, e);
        } catch (IllegalArgumentException e) {
            failed(selected.id, e.getMessage());
            throw new IllegalStateException(e.getMessage(), e);
        }
    }

    public static Map<String, String> getFailures() {
        synchronized (failures) { return new LinkedHashMap<String, String>(failures); }
    }
}
