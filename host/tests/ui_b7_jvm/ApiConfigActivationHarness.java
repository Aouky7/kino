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
import java.util.TreeSet;

import com.orhanobut.hawk.Hawk;
import com.github.tvbox.osc.mobile.node.NodeJsSpiderService;
import com.github.tvbox.osc.mobile.node.NodePhase;
import core.ui.fixture.Function0Double;
import core.ui.fixture.Function1Double;
import core.ui.fixture.SchedulerBridge;

/**
 * Runs the B9b3a {@code ApiConfigViewModel} activation entry points against one side JAR.
 *
 * <p>`activate` only launches; `apply` and `save` decide between activating, invoking the callback
 * or copying a node cache policy; `remove` rewrites the persisted rows and then either resets the
 * active source, activates its successor or launches the node removal.  The coroutine builder
 * double never runs the launched block, so the released {@code invokeSuspend} bodies stay in the
 * released DEX; what is compared is the launch, the captures and the store each call leaves.
 */
public final class ApiConfigActivationHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.ApiConfigViewModel";
    private static final String API_LINE = "com.github.tvbox.osc.mobile.data.ApiLine";
    private static final String ACTIVITY = "android.app.Activity";
    private static final String AGGREGATE =
            "clan://localhost/KoreOwn_/peekpro_sources/sources.json";
    private static final String NODE_URL = "http://node.example/cache/index.js.md5";
    private static final String PLAIN_URL = "http://a.example/api";

    private ApiConfigActivationHarness() {
    }

    public static void main(String[] args) throws Exception {
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(args[1]).toUri().toURL()},
                ApiConfigActivationHarness.class.getClassLoader());
        List<Map<String, String>> rows = new ArrayList<Map<String, String>>();
        for (String[] scenario : SCENARIOS) {
            rows.add(run(side, scenario[0], scenario[1]));
        }
        Files.write(Paths.get(args[0]), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    /** case name, case kind. */
    private static final String[][] SCENARIOS = {
            {"activate-launch", "activate"},
            {"apply-aggregate", "apply-aggregate"},
            {"apply-active-force", "apply-force"},
            {"apply-active-node-ready", "apply-node-ready"},
            {"apply-active-node-idle", "apply-node-idle"},
            {"apply-inactive", "apply-inactive"},
            {"save-null-line", "save-null"},
            {"save-active", "save-active"},
            {"save-inactive", "save-inactive"},
            {"save-node-cache", "save-node"},
            {"remove-active-empty", "remove-empty"},
            {"remove-active-next", "remove-next"},
            {"remove-inactive-node", "remove-node"},
            {"remove-inactive-plain", "remove-plain"},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String kind)
            throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        Hawk.reset();
        NodeJsSpiderService.setPhase(NodePhase.Ready);
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Class<?> activityClass = Class.forName(ACTIVITY, true, side);
        Class<?> lineClass = Class.forName(API_LINE, true, side);
        Function0Double done = new Function0Double();
        Function1Double callback = new Function1Double();
        String result = "launched";
        String thrown = "";
        Object model = null;
        Object activity = activityClass.getConstructor().newInstance();
        try {
            if (kind.equals("activate")) {
                seed("", PLAIN_URL);
                model = modelClass.getConstructor().newInstance();
                modelClass.getMethod("activate", activityClass, String.class,
                        kotlin.jvm.functions.Function0.class)
                        .invoke(model, activity, "http://new.example/api", done);
            } else if (kind.startsWith("apply")) {
                if (kind.equals("apply-aggregate")) {
                    seed("", AGGREGATE);
                } else if (kind.equals("apply-inactive")) {
                    seed(PLAIN_URL, PLAIN_URL);
                } else {
                    seed(NODE_URL, NODE_URL);
                }
                model = modelClass.getConstructor().newInstance();
                if (kind.equals("apply-node-idle")) {
                    NodeJsSpiderService.setPhase(NodePhase.Idle);
                }
                Object line;
                if (kind.equals("apply-aggregate")) {
                    line = line(lineClass, "Aggregate", AGGREGATE);
                } else if (kind.equals("apply-inactive")) {
                    line = line(lineClass, "Beta", "http://b.example/api");
                } else {
                    line = line(lineClass, "Node", NODE_URL);
                }
                modelClass.getMethod("apply", lineClass, activityClass, boolean.class,
                        kotlin.jvm.functions.Function0.class)
                        .invoke(model, line, activity, kind.equals("apply-force"), done);
                result = kind.equals("apply-node-ready") ? "callback" : "launched";
            } else if (kind.startsWith("save")) {
                if (kind.equals("save-active")) {
                    seed(PLAIN_URL, PLAIN_URL);
                } else if (kind.equals("save-node")) {
                    seed("", NODE_URL);
                } else {
                    seed("", PLAIN_URL);
                }
                model = modelClass.getConstructor().newInstance();
                if (kind.equals("save-null")) {
                    modelClass.getMethod("save", lineClass, String.class, String.class,
                            activityClass, kotlin.jvm.functions.Function0.class)
                            .invoke(model, null, "Fresh", "http://fresh.example/api", activity,
                                    done);
                    result = "launched";
                } else if (kind.equals("save-node")) {
                    Object line = line(lineClass, "Old node", NODE_URL);
                    modelClass.getMethod("save", lineClass, String.class, String.class,
                            activityClass, kotlin.jvm.functions.Function0.class)
                            .invoke(model, line, "Old node",
                                    "http://node.example/alt/index.js.md5", activity, done);
                    result = "callback";
                } else {
                    Object line = line(lineClass, "Alpha", PLAIN_URL);
                    modelClass.getMethod("save", lineClass, String.class, String.class,
                            activityClass, kotlin.jvm.functions.Function0.class)
                            .invoke(model, line, "Alpha two", PLAIN_URL, activity, done);
                    result = kind.equals("save-active") ? "launched" : "callback";
                }
            } else {
                if (kind.equals("remove-empty")) {
                    seed(PLAIN_URL, PLAIN_URL);
                } else if (kind.equals("remove-next")) {
                    seed(PLAIN_URL, PLAIN_URL, "http://b.example/api");
                } else if (kind.equals("remove-node")) {
                    seed(PLAIN_URL, NODE_URL, PLAIN_URL);
                } else {
                    seed("http://b.example/api", PLAIN_URL, "http://b.example/api");
                }
                model = modelClass.getConstructor().newInstance();
                Object line;
                if (kind.equals("remove-node")) {
                    line = line(lineClass, "Node", NODE_URL);
                } else {
                    line = line(lineClass, "Alpha", PLAIN_URL);
                }
                modelClass.getMethod("remove", lineClass, activityClass,
                        kotlin.jvm.functions.Function0.class).invoke(model, line, activity, done);
                if (kind.equals("remove-plain")) {
                    result = "silent";
                }
            }
        } catch (java.lang.reflect.InvocationTargetException error) {
            Throwable cause = error.getCause();
            thrown = cause == null ? error.toString()
                    : cause.getClass().getName() + "|" + cause.getMessage();
        }
        row.put("events", String.valueOf(SchedulerBridge.EVENTS));
        row.put("blockClass", SchedulerBridge.lastBlock == null ? "null"
                : SchedulerBridge.lastBlock.getClass().getName());
        row.put("captures", captures(SchedulerBridge.lastBlock));
        row.put("store", store());
        row.put("result", result);
        row.put("thrown", thrown);
        return row;
    }

    /** Persists the rows (name {@code Site}) and the active url the constructor will pick up. */
    private static void seed(String activeUrl, String... urls) {
        List<String> lines = new ArrayList<String>();
        for (String url : urls) {
            lines.add("Site\t" + url);
        }
        Hawk.put("api_line_list", lines);
        Hawk.put("api_url", activeUrl);
    }

    private static Object line(Class<?> lineClass, String name, String url) throws Exception {
        Constructor<?> constructor = lineClass.getConstructor(String.class, String.class,
                String.class);
        String raw = "Site\t" + url;
        return constructor.newInstance(name, url, raw);
    }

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

    private static String store() {
        List<String> rows = new ArrayList<String>();
        for (String key : new TreeSet<String>(Hawk.STORE.keySet())) {
            rows.add(key + "=" + renderList(Hawk.STORE.get(key)));
        }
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
        if (value instanceof List) {
            return String.valueOf(value);
        }
        return value.getClass().getName();
    }

    private static String renderList(Object value) {
        return render(value);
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