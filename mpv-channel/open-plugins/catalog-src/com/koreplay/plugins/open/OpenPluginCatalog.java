package com.koreplay.plugins.open;

import androidx.compose.material.icons.Icons;
import androidx.compose.material.icons.rounded.DashboardKt;
import androidx.compose.material.icons.rounded.ExtensionKt;
import androidx.compose.material.icons.rounded.PlayCircleKt;
import androidx.compose.material.icons.rounded.TerminalKt;
import androidx.compose.ui.graphics.vector.ImageVector;
import com.github.tvbox.osc.mobile.extension.MobileExtensions;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.InstalledPlugin;
import com.github.tvbox.osc.mobile.plugins.manager.PluginGroup;
import com.github.tvbox.osc.mobile.plugins.manager.PluginManagerState;
import com.github.tvbox.osc.mobile.plugins.manager.PluginSpec;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.InputStream;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import org.json.JSONObject;

/** Presentation metadata only: authentication remains in PluginPackageInstaller. */
public final class OpenPluginCatalog {
    private static final String[] CATEGORIES = {"ui", "runtime", "player", "extension", "other"};
    private static final String[] TITLES = {"界面", "运行环境", "播放引擎", "扩展功能", "其他插件"};
    private static final String[] HINTS = {"界面插件独立安装", "按数据源需要安装", "按需安装播放引擎", "安装并重新打开应用后生效", "未分类或加载失败的插件"};
    private static final int MAX_METADATA = 8 * 1024 * 1024;
    private static final Field FILE = fileField();
    private static final Map<String, Cached> cache = new HashMap<String, Cached>();
    private static final Map<String, Entry> known = new HashMap<String, Entry>();
    private static final Map<String, String> lastPlayerFailures = new HashMap<String, String>();
    private static List<InstalledPlugin> snapshotInstalled;
    private static Map<String, String> snapshotFailures;
    private static List<PluginGroup> snapshotGroups = Collections.emptyList();
    private static List<PluginSpec> snapshotSpecs = Collections.emptyList();

    private OpenPluginCatalog() {}

    private static Field fileField() {
        try {
            // v11 keeps this field private and has no getter; do not expand its public ABI.
            Field field = InstalledPlugin.class.getDeclaredField("file");
            field.setAccessible(true);
            return field;
        } catch (Exception ignored) {
            return null;
        }
    }

    private static File file(InstalledPlugin plugin) {
        if (FILE == null) return null;
        try { return (File) FILE.get(plugin); }
        catch (Exception ignored) { return null; }
    }

    private static String key(File file) {
        if (file == null) return "";
        try { return file.getCanonicalPath(); }
        catch (Exception ignored) { return file.getAbsolutePath(); }
    }

    private static JSONObject read(File file, String id) throws Exception {
        if (file == null) throw new IllegalArgumentException("Missing installed plugin file");
        try (ZipFile zip = new ZipFile(file)) {
            ZipEntry entry = zip.getEntry("plugin.json");
            if (entry == null || entry.getSize() > MAX_METADATA) throw new IllegalArgumentException("Metadata size");
            try (InputStream input = zip.getInputStream(entry); ByteArrayOutputStream output = new ByteArrayOutputStream()) {
                byte[] buffer = new byte[4096];
                int size;
                while ((size = input.read(buffer)) != -1) {
                    if (output.size() + size > MAX_METADATA) throw new IllegalArgumentException("Metadata size");
                    output.write(buffer, 0, size);
                }
                JSONObject object = new JSONObject(new String(output.toByteArray(), StandardCharsets.UTF_8));
                if (!id.equals(object.optString("pluginId"))) throw new IllegalArgumentException("Metadata identity");
                return object;
            }
        }
    }

    private static String text(String value, String fallback) {
        return value == null || value.trim().isEmpty() ? fallback : value;
    }

    private static String legacyCategory(InstalledPlugin plugin) {
        String id = plugin.getId();
        if ("ui".equals(id)) return "ui";
        if ("java".equals(id) || "python".equals(id) || "node".equals(id) || "quickjs".equals(id)) return "runtime";
        if ("media3".equals(id) || "ijk".equals(id) || "mpv".equals(id)) return "player";
        return plugin.getExtension() ? "extension" : "other";
    }

    private static int legacyOrder(String id) {
        if ("python".equals(id) || "ijk".equals(id) || "zhuiju".equals(id)) return 20;
        if ("node".equals(id) || "mpv".equals(id)) return 30;
        if ("quickjs".equals(id)) return 40;
        if ("ui".equals(id) || "java".equals(id) || "media3".equals(id) || "nodeprojects".equals(id)) return 10;
        return 1000;
    }

    private static String legacyTitle(String id) {
        if ("ui".equals(id)) return "界面插件";
        if ("java".equals(id)) return "Java";
        if ("python".equals(id)) return "Python";
        if ("node".equals(id)) return "Node.js";
        if ("quickjs".equals(id)) return "QuickJS";
        if ("media3".equals(id)) return "Exo / Media3";
        if ("ijk".equals(id)) return "IJK";
        if ("mpv".equals(id)) return "MPV";
        return id;
    }

    private static String normalized(String category) {
        for (String item : CATEGORIES) if (item.equals(category)) return item;
        return "other";
    }

    private static int integer(JSONObject object, String name, int fallback) {
        Object value = object.opt(name);
        if (!(value instanceof Number)) return fallback;
        double number = ((Number) value).doubleValue();
        if (number < Integer.MIN_VALUE || number > Integer.MAX_VALUE || number != Math.rint(number)) return fallback;
        return (int) number;
    }

    private static synchronized Entry metadata(InstalledPlugin plugin) {
        String id = plugin.getId();
        File file = file(plugin);
        String path = key(file);
        long length = file == null ? -1 : file.length();
        long modified = file == null ? -1 : file.lastModified();
        Cached previous = cache.get(path);
        if (previous != null && previous.id.equals(id) && previous.version.equals(plugin.getVersion())
                && previous.length == length && previous.modified == modified) return previous.entry;
        String category = legacyCategory(plugin);
        String title = text(plugin.getTitle(), id);
        String description = text(plugin.getDescription(), "插件");
        int order = legacyOrder(id);
        try {
            JSONObject object = read(file, id);
            boolean legacy = !object.has("category");
            category = legacy ? category : normalized(object.optString("category"));
            order = integer(object, "displayOrder", legacy ? order : 1000);
            title = text(object.optString("title"), title);
            if (legacy && title.equals(id)) title = legacyTitle(id);
            description = text(object.optString("description"), description);
        } catch (Exception ignored) {
            // Keep the verified model visible even when its presentation metadata is unavailable.
        }
        Entry entry = new Entry(id, normalized(category), title, description, order);
        if (file != null) cache.put(path, new Cached(id, plugin.getVersion(), length, modified, entry));
        known.put(id, entry);
        return entry;
    }

    public static String category(InstalledPlugin plugin) { return metadata(plugin).category; }
    public static int order(InstalledPlugin plugin) { return metadata(plugin).order; }

    /** Called on install/refresh, never from a render loop; invalidates same-stamp replacements too. */
    public static synchronized void remember(List<InstalledPlugin> installed) {
        for (InstalledPlugin plugin : installed) {
            cache.remove(key(file(plugin)));
            metadata(plugin);
        }
        snapshotInstalled = null;
        snapshotFailures = null;
    }

    public static synchronized String title(String id) {
        Entry entry = known.get(id);
        return entry == null ? id : entry.title;
    }

    private static synchronized void snapshot(PluginManagerState state) {
        List<InstalledPlugin> installed = state.getInstalled();
        Map<String, String> failures = state.getFailures();
        if (snapshotInstalled == installed && snapshotFailures == failures) return;
        LinkedHashMap<String, Entry> entries = new LinkedHashMap<String, Entry>();
        for (InstalledPlugin plugin : installed) entries.put(plugin.getId(), metadata(plugin));
        for (String id : failures.keySet()) {
            if (entries.containsKey(id)) continue;
            Entry previous = known.get(id);
            entries.put(id, previous == null ? new Entry(id, "other", id, "加载失败的插件", 1000) : previous);
        }
        ArrayList<Entry> ordered = new ArrayList<Entry>(entries.values());
        Collections.sort(ordered, new Comparator<Entry>() {
            @Override public int compare(Entry left, Entry right) {
                int category = rank(left.category) - rank(right.category);
                if (category != 0) return category;
                int order = Integer.compare(left.order, right.order);
                return order != 0 ? order : left.id.compareTo(right.id);
            }
        });
        ArrayList<PluginGroup> groups = new ArrayList<PluginGroup>();
        ArrayList<PluginSpec> specs = new ArrayList<PluginSpec>();
        for (int index = 0; index < CATEGORIES.length; index++) {
            ArrayList<PluginSpec> items = new ArrayList<PluginSpec>();
            for (Entry entry : ordered) {
                if (!CATEGORIES[index].equals(entry.category)) continue;
                PluginSpec spec = new PluginSpec(entry.id, entry.description, icon(entry.category));
                items.add(spec);
                specs.add(spec);
            }
            if (!items.isEmpty()) groups.add(new PluginGroup(TITLES[index], HINTS[index], Collections.unmodifiableList(items)));
        }
        snapshotInstalled = installed;
        snapshotFailures = failures;
        snapshotGroups = Collections.unmodifiableList(groups);
        snapshotSpecs = Collections.unmodifiableList(specs);
    }

    private static int rank(String category) {
        for (int index = 0; index < CATEGORIES.length; index++) if (CATEGORIES[index].equals(category)) return index;
        return CATEGORIES.length - 1;
    }

    private static ImageVector icon(String category) {
        if ("ui".equals(category)) return DashboardKt.getDashboard(Icons.Rounded.INSTANCE);
        if ("runtime".equals(category)) return TerminalKt.getTerminal(Icons.Rounded.INSTANCE);
        if ("player".equals(category)) return PlayCircleKt.getPlayCircle(Icons.Rounded.INSTANCE);
        return ExtensionKt.getExtension(Icons.Rounded.INSTANCE);
    }

    public static synchronized List<PluginGroup> groups(PluginManagerState state) { snapshot(state); return snapshotGroups; }
    public static synchronized List<PluginSpec> specs(PluginManagerState state) { snapshot(state); return snapshotSpecs; }

    public static boolean needsUi(PluginManagerState state) {
        if (state.getLoading()) return false;
        for (InstalledPlugin plugin : state.getInstalled()) {
            // Root UI capability is still named ui; category only controls catalogue grouping.
            if ("ui".equals(plugin.getId()) && !state.getFailures().containsKey(plugin.getId())) return false;
        }
        return true;
    }

    public static float progress(int installed, int total) {
        return total <= 0 ? 0f : Math.max(0f, Math.min(1f, (float) installed / total));
    }

    public static synchronized Map<String, String> failures(Map<String, String> previous) {
        LinkedHashMap<String, String> result = new LinkedHashMap<String, String>(previous);
        result.putAll(MobileExtensions.INSTANCE.getFailures());
        Map<String, String> player = OpenPlayers.getFailures();
        for (String id : lastPlayerFailures.keySet()) {
            if (!player.containsKey(id) && "播放器工厂加载失败".equals(result.get(id))) result.remove(id);
        }
        for (Map.Entry<String, String> failure : player.entrySet()) {
            result.put(failure.getKey(), "播放器工厂加载失败");
        }
        lastPlayerFailures.clear();
        lastPlayerFailures.putAll(player);
        return result;
    }

    private static final class Entry {
        final String id, category, title, description;
        final int order;
        Entry(String id, String category, String title, String description, int order) {
            this.id = id; this.category = category; this.title = title; this.description = description; this.order = order;
        }
    }

    private static final class Cached {
        final String id, version;
        final long length, modified;
        final Entry entry;
        Cached(String id, String version, long length, long modified, Entry entry) {
            this.id = id; this.version = version; this.length = length; this.modified = modified; this.entry = entry;
        }
    }
}
