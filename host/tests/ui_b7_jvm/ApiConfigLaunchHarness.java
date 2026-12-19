import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import com.orhanobut.hawk.Hawk;
import core.ui.fixture.Function0Double;
import core.ui.fixture.Function1Double;
import core.ui.fixture.SchedulerBridge;

/**
 * Runs the B9b2 {@code ApiConfigViewModel} custom-source members against one side JAR.
 *
 * <p>Every member in this batch only resolves the view-model scope and launches one shipped
 * continuation, so the comparison is the launch itself: which block class was handed to the
 * builder, which values that block captured (read back from its declared fields) and which flags
 * were passed.  The builder double never runs the block, so the released {@code invokeSuspend}
 * bodies stay untouched and no Android, dialog, store or network code executes.
 */
public final class ApiConfigLaunchHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.ApiConfigViewModel";
    private static final String RECORD =
            "com.github.tvbox.osc.mobile.data.LocalScriptSourceStore$Record";
    private static final String API_LINE = "com.github.tvbox.osc.mobile.data.ApiLine";
    private static final String ACTIVITY = "android.app.Activity";

    private ApiConfigLaunchHarness() {
    }

    public static void main(String[] args) throws Exception {
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(args[1]).toUri().toURL()},
                ApiConfigLaunchHarness.class.getClassLoader());
        List<Map<String, String>> rows = new ArrayList<Map<String, String>>();
        for (String[] scenario : SCENARIOS) {
            rows.add(run(side, scenario[0], scenario[1]));
        }
        Files.write(Paths.get(args[0]), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    /** case name, case kind. */
    private static final String[][] SCENARIOS = {
            {"add-custom-http", "add"},
            {"update-custom", "update"},
            {"delete-custom", "delete"},
            {"import-local", "import"},
            {"sync-prune-only", "sync-prune"},
            {"sync-drop-only", "sync-drop"},
            {"remove-custom", "remove"},
            {"reorder-custom", "reorder"},
            {"clear-node-node", "clear-node"},
            {"clear-node-plain", "clear-plain"},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String kind)
            throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        Hawk.reset();
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Class<?> activityClass = Class.forName(ACTIVITY, true, side);
        Class<?> lineClass = Class.forName(API_LINE, true, side);
        Object model = modelClass.getConstructor().newInstance();
        Object activity = activityClass.getConstructor().newInstance();
        Function1Double callback = new Function1Double();
        Function0Double done = new Function0Double();
        String result = "launched";
        String thrown = "";
        try {
            if (kind.equals("add")) {
                modelClass.getMethod("addCustomHttpSource", activityClass, String.class,
                        String.class, String.class, int.class, String.class, String.class,
                        kotlin.jvm.functions.Function1.class)
                        .invoke(model, activity, "Site A", "http://a.example/api", "http", 2,
                                "js", "http://a.example/api?ext=1", callback);
            } else if (kind.equals("update")) {
                Object record = record(side);
                modelClass.getMethod("updateCustomSource", activityClass,
                        Class.forName(RECORD, true, side), kotlin.jvm.functions.Function1.class)
                        .invoke(model, activity, record, callback);
            } else if (kind.equals("delete")) {
                modelClass.getMethod("deleteCustomSource", activityClass, String.class,
                        kotlin.jvm.functions.Function1.class)
                        .invoke(model, activity, "key-7", callback);
            } else if (kind.equals("import")) {
                List<String> uris = new ArrayList<String>();
                uris.add("content://doc/1");
                uris.add("content://doc/2");
                modelClass.getMethod("importLocalScripts", activityClass, List.class,
                        kotlin.jvm.functions.Function1.class)
                        .invoke(model, activity, uris, callback);
            } else if (kind.equals("sync-prune")) {
                modelClass.getMethod("syncLocalScriptSources", activityClass, boolean.class,
                        boolean.class, kotlin.jvm.functions.Function1.class)
                        .invoke(model, activity, true, false, callback);
            } else if (kind.equals("sync-drop")) {
                modelClass.getMethod("syncLocalScriptSources", activityClass, boolean.class,
                        boolean.class, kotlin.jvm.functions.Function1.class)
                        .invoke(model, activity, false, true, callback);
            } else if (kind.equals("remove")) {
                modelClass.getMethod("removeCustomSources", activityClass,
                        kotlin.jvm.functions.Function0.class).invoke(model, activity, done);
            } else if (kind.equals("reorder")) {
                List<String> keys = new ArrayList<String>();
                keys.add("b");
                keys.add("a");
                modelClass.getMethod("reorderCustomSources", List.class,
                        kotlin.jvm.functions.Function1.class).invoke(model, keys, callback);
            } else if (kind.equals("clear-node") || kind.equals("clear-plain")) {
                Object line = line(side, lineClass, kind.equals("clear-node"));
                modelClass.getMethod("clearNodeCache", lineClass, activityClass,
                        kotlin.jvm.functions.Function1.class,
                        kotlin.jvm.functions.Function0.class)
                        .invoke(model, line, activity, callback, done);
                result = kind.equals("clear-node") ? "launched" : "skipped";
            }
        } catch (java.lang.reflect.InvocationTargetException error) {
            Throwable cause = error.getCause();
            thrown = cause == null ? error.toString() : cause.getClass().getName();
        }
        row.put("events", String.valueOf(SchedulerBridge.EVENTS));
        row.put("blockClass", SchedulerBridge.lastBlock == null ? "null"
                : SchedulerBridge.lastBlock.getClass().getName());
        row.put("captures", captures(SchedulerBridge.lastBlock));
        row.put("scope", SchedulerBridge.lastScope == null ? "null"
                : SchedulerBridge.lastScope.getClass().getName());
        row.put("job", SchedulerBridge.lastJob == null ? "null"
                : SchedulerBridge.lastJob.getClass().getName());
        row.put("result", result);
        row.put("thrown", thrown);
        return row;
    }

    private static Object record(URLClassLoader side) throws Exception {
        Constructor<?> constructor = Class.forName(RECORD, true, side).getConstructor(
                String.class, String.class, String.class, String.class, String.class,
                String.class, Integer.class, String.class, String.class, String.class);
        return constructor.newInstance("id-1", "Script A", "key-a", "/scripts/a.js", "js",
                "http://a.example/api", Integer.valueOf(1), "ext", "digest", "2026-12-19");
    }

    private static Object line(URLClassLoader side, Class<?> lineClass, boolean node)
            throws Exception {
        String url = node ? "clan://localhost/KoreOwn_/cache/index.js.md5"
                : "http://a.example/api";
        return lineClass.getConstructor(String.class, String.class, String.class)
                .newInstance("Site A", url, "Site A\t" + url);
    }

    /** Reads the captured values back from the block's declared fields. */
    private static String captures(Object block) throws Exception {
        if (block == null) {
            return "null";
        }
        List<String> rows = new ArrayList<String>();
        for (Field field : block.getClass().getDeclaredFields()) {
            field.setAccessible(true);
            rows.add(field.getName() + "=" + render(field.get(block)));
        }
        Collections.sort(rows);
        return String.valueOf(rows);
    }

    private static String render(Object value) {
        if (value == null) {
            return "null";
        }
        if (value instanceof String) {
            return "'" + value + "'";
        }
        if (value instanceof Boolean || value instanceof Integer) {
            return String.valueOf(value);
        }
        return value.getClass().getName();
    }

    private static String json(List<Map<String, String>> rows) {
        StringBuilder text = new StringBuilder("[");
        for (int i = 0; i < rows.size(); i++) {
            if (i > 0) {
                text.append(',');
            }
            text.append("\n  {");
            int index = 0;
            for (Map.Entry<String, String> entry : rows.get(i).entrySet()) {
                if (index++ > 0) {
                    text.append(", ");
                }
                text.append('"').append(entry.getKey()).append("\": ")
                        .append(quote(entry.getValue()));
            }
            text.append('}');
        }
        return text.append("\n]\n").toString();
    }

    private static String quote(String value) {
        StringBuilder text = new StringBuilder("\"");
        for (int i = 0; i < value.length(); i++) {
            char c = value.charAt(i);
            if (c == '"' || c == '\\') {
                text.append('\\').append(c);
            } else if (c < 0x20) {
                text.append(String.format("\\u%04x", (int) c));
            } else {
                text.append(c);
            }
        }
        return text.append('"').toString();
    }
}