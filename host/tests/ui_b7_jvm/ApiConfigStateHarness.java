import java.lang.reflect.Field;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;

import com.orhanobut.hawk.Hawk;
import core.ui.fixture.FakeStateFlow;
import core.ui.fixture.SchedulerBridge;

/**
 * Runs the B9b1 {@code ApiConfigViewModel} members against one side JAR: the persisted refresh,
 * the row reorder, the local-script line sync and the per-api home memory.
 *
 * <p>The view model is constructed for real, so every scenario starts from the shipped (or
 * rebuilt) constructor and its own {@code refresh}.  The flow and mutex factories are doubles and
 * {@code Hawk} keeps an in-memory store; the line store, the codec, the local-script aggregate
 * store and the node api store are the shipped classes, and the synthetic updaters the members
 * hand to the store are the shipped ones too.  This is neither Android nor device testing.
 */
public final class ApiConfigStateHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.ApiConfigViewModel";
    private static final String HOME_API = "http://api.example/node.js";
    private static final String CUSTOM_API =
            "clan://localhost/KoreOwn_/peekpro_sources/sources.json";
    // LocalScriptSourceStore.configName() in the shipped class.
    private static final String CUSTOM_NAME = "\u81ea\u5b9a\u4e49\u7ad9\u6e90";
    private static final String CUSTOM_LINE = CUSTOM_NAME + "\t" + CUSTOM_API;

    private ApiConfigStateHarness() {
    }

    public static void main(String[] args) throws Exception {
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(args[1]).toUri().toURL()},
                ApiConfigStateHarness.class.getClassLoader());
        List<Map<String, String>> rows = new ArrayList<Map<String, String>>();
        for (String[] scenario : SCENARIOS) {
            rows.add(run(side, scenario[0], scenario[1]));
        }
        Files.write(Paths.get(args[0]), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    /** case name, case kind. */
    private static final String[][] SCENARIOS = {
            {"construct-empty", "empty"},
            {"construct-seeded", "seeded"},
            {"refresh-dirty", "refresh"},
            {"move-forward", "move-forward"},
            {"move-same", "move-same"},
            {"move-low", "move-low"},
            {"move-high", "move-high"},
            {"move-backward", "move-backward"},
            {"custom-replace", "custom-replace"},
            {"custom-insert", "custom-insert"},
            {"custom-add-missing", "custom-false"},
            {"remember-home", "remember"},
            {"remember-empty", "remember-empty"},
            {"restore-home", "restore"},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String kind)
            throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        Hawk.reset();
        if (kind.startsWith("custom")) {
            seedCustom(kind);
        } else if (kind.equals("empty") || kind.equals("refresh")) {
            // Nothing persisted; `refresh` seeds after the object exists.
        } else {
            seedLines();
        }
        if (kind.equals("remember") || kind.equals("remember-empty") || kind.equals("restore")) {
            Hawk.put("home_api", "home-initial");
        }
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Object model = modelClass.getConstructor().newInstance();
        String result = "constructed";
        if (kind.equals("refresh")) {
            FakeStateFlow lines = cell(modelClass, model, "_lines");
            lines.value = "junk";
            seedLines();
            modelClass.getMethod("refresh").invoke(model);
            result = "refreshed";
        } else if (kind.equals("move-forward")) {
            move(modelClass, model, 0, 2);
            result = "moved";
        } else if (kind.equals("move-same")) {
            move(modelClass, model, 1, 1);
            result = "same";
        } else if (kind.equals("move-low")) {
            move(modelClass, model, -1, 0);
            result = "low";
        } else if (kind.equals("move-high")) {
            move(modelClass, model, 0, 3);
            result = "high";
        } else if (kind.equals("move-backward")) {
            move(modelClass, model, 2, 0);
            result = "moved";
        } else if (kind.equals("custom-replace")) {
            ensure(modelClass, model, true);
            result = "replaced";
        } else if (kind.equals("custom-insert")) {
            ensure(modelClass, model, true);
            result = "inserted";
        } else if (kind.equals("custom-false")) {
            ensure(modelClass, model, false);
            result = "prepended";
        } else if (kind.equals("remember")) {
            modelClass.getMethod("rememberHome", String.class).invoke(model, HOME_API);
            modelClass.getMethod("rememberHome", String.class).invoke(model, "");
            result = "remembered";
        } else if (kind.equals("remember-empty")) {
            modelClass.getMethod("rememberHome", String.class).invoke(model, "");
            result = "skipped";
        } else if (kind.equals("restore")) {
            modelClass.getMethod("rememberHome", String.class).invoke(model, HOME_API);
            Hawk.put("home_api", "home-cleared");
            modelClass.getMethod("restoreHome", String.class).invoke(model, HOME_API);
            result = "restored";
        }
        row.put("statics", statics(modelClass));
        row.put("cells", cells(modelClass, model));
        row.put("getters", getters(modelClass, model));
        row.put("store", store());
        row.put("events", String.valueOf(SchedulerBridge.EVENTS));
        row.put("network", String.valueOf(SchedulerBridge.NETWORK));
        row.put("result", result);
        row.put("thrown", "");
        return row;
    }

    private static void seedLines() {
        List<String> lines = new ArrayList<String>();
        lines.add("Alpha" + "\t" + "http://a.example/1");
        lines.add("Beta" + "\t" + "http://b.example/2");
        lines.add("Solo");
        Hawk.put("api_line_list", lines);
        Hawk.put("api_url", "http://active.example/cms");
    }

    private static void seedCustom(String kind) {
        List<String> lines = new ArrayList<String>();
        if (kind.equals("custom-replace") || kind.equals("custom-false")) {
            lines.add("Old" + "\t" + CUSTOM_API);
        } else {
            lines.add("Alpha" + "\t" + "http://a.example/1");
        }
        Hawk.put("api_line_list", lines);
        Hawk.put("api_url", "http://active.example/cms");
    }

    private static void move(Class<?> modelClass, Object model, int from, int to)
            throws Exception {
        modelClass.getMethod("move", int.class, int.class).invoke(model, from, to);
    }

    private static void ensure(Class<?> modelClass, Object model, boolean replace)
            throws Exception {
        modelClass.getMethod("ensureCustomSourceLine", boolean.class).invoke(model, replace);
    }

    private static String statics(Class<?> modelClass) throws Exception {
        List<String> rows = new ArrayList<String>();
        for (String name : new String[]{"$stable", "Companion", "activationMutex"}) {
            Field field = modelClass.getDeclaredField(name);
            field.setAccessible(true);
            Object value = field.get(null);
            // Identity hashes differ between the two JVM runs, so objects are compared by shape.
            rows.add(name + "=" + (value == null ? "null" : value.getClass().getName()
                    + ":" + (value instanceof Number ? String.valueOf(value) : "instance")));
        }
        return String.valueOf(rows);
    }

    private static String cells(Class<?> modelClass, Object model) throws Exception {
        List<String> rows = new ArrayList<String>();
        for (String name : new String[]{"_lines", "lines", "_activeUrl", "activeUrl", "_status",
                "status"}) {
            Object flow = field(modelClass, model, name);
            rows.add(name + "=" + flow.getClass().getName() + (flow instanceof FakeStateFlow
                    ? "{" + value((FakeStateFlow) flow) + ", stores="
                      + ((FakeStateFlow) flow).stores + "}" : ""));
        }
        rows.add("linesSameAsCell=" + (field(modelClass, model, "lines")
                == field(modelClass, model, "_lines")));
        return String.valueOf(rows);
    }

    private static String getters(Class<?> modelClass, Object model) throws Exception {
        List<String> rows = new ArrayList<String>();
        for (String[] pair : new String[][]{{"getLines", "lines"}, {"getActiveUrl", "activeUrl"},
                {"getStatus", "status"}}) {
            Object returned = modelClass.getMethod(pair[0]).invoke(model);
            rows.add(pair[0] + "=" + (returned == field(modelClass, model, pair[1])));
        }
        return String.valueOf(rows);
    }

    private static FakeStateFlow cell(Class<?> modelClass, Object model, String name)
            throws Exception {
        return (FakeStateFlow) field(modelClass, model, name);
    }

    private static String store() {
        List<String> rows = new ArrayList<String>();
        for (String key : new TreeSet<String>(Hawk.STORE.keySet())) {
            rows.add(key + "=" + value(Hawk.STORE.get(key)));
        }
        return String.valueOf(rows);
    }

    private static String value(FakeStateFlow flow) {
        return value(flow.value);
    }

    private static String value(Object value) {
        if (value == null) {
            return "null";
        }
        if (value instanceof java.util.Collection) {
            return "size:" + ((java.util.Collection<?>) value).size() + ":"
                    + String.valueOf(value);
        }
        return value.getClass().getSimpleName() + ":" + String.valueOf(value);
    }

    private static Object field(Class<?> modelClass, Object model, String name) throws Exception {
        Field field = modelClass.getDeclaredField(name);
        field.setAccessible(true);
        return field.get(model);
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