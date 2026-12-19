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

import com.github.tvbox.osc.mobile.node.NodeJsSpiderService;
import com.orhanobut.hawk.Hawk;
import core.ui.fixture.ContinuationDouble;
import core.ui.fixture.SchedulerBridge;

/**
 * Runs the B9b3d {@code restorePrevious} machine against one side JAR.
 *
 * <p>The machine rejects an empty target, a no-op restore and a target that is no longer
 * persisted; otherwise it persists the target, restores the home memory, refreshes and then
 * either primes the node runtime (two scripted host calls wrapped in runCatching) or re-activates
 * the traditional path.  The returned value, the persisted store and the event trail are compared,
 * plus a pre-built continuation resume.
 */
public final class ApiConfigRestoreHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.ApiConfigViewModel";
    private static final String ACTIVITY = "android.app.Activity";
    private static final String RESTORE_CONT = "com.github.tvbox.osc.mobile.data.ApiConfigViewModel"
            + "$restorePrevious$1";
    private static final String PLAIN = "http://a.example/api";
    private static final String NODE = "http://node.example/cache/index.js.md5";

    private ApiConfigRestoreHarness() {
    }

    public static void main(String[] args) throws Exception {
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(args[1]).toUri().toURL()},
                ApiConfigRestoreHarness.class.getClassLoader());
        List<Map<String, String>> rows = new ArrayList<Map<String, String>>();
        for (String[] scenario : SCENARIOS) {
            rows.add(run(side, scenario[0], scenario[1]));
        }
        Files.write(Paths.get(args[0]), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    private static final String[][] SCENARIOS = {
            {"restore-empty", "empty"},
            {"restore-same", "same"},
            {"restore-unknown", "unknown"},
            {"restore-node", "node"},
            {"restore-plain", "plain"},
            {"restore-resume", "resume"},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String kind)
            throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        Hawk.reset();
        NodeJsSpiderService.cachedError = null;
        NodeJsSpiderService.fetchError = null;
        NodeJsSpiderService.cachedCount = Integer.valueOf(1);
        NodeJsSpiderService.mergedCount = Integer.valueOf(2);
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Class<?> activityClass = Class.forName(ACTIVITY, true, side);
        String seed = kind.equals("node") || kind.equals("node-errors") || kind.equals("resume")
                ? NODE : PLAIN;
        List<String> lines = new ArrayList<String>();
        lines.add("Site\t" + seed);
        Hawk.put("api_line_list", lines);
        Hawk.put("api_url", "http://prev.example/api");
        Hawk.put("home_api", "home-prev");
        Object model = modelClass.getConstructor().newInstance();
        Object activity = activityClass.getConstructor().newInstance();
        String target = seed;
        String current = "";
        if (kind.equals("empty")) {
            target = "";
        } else if (kind.equals("same")) {
            current = PLAIN;
        } else if (kind.equals("unknown")) {
            target = "http://gone.example/api";
        } else if (kind.equals("node-errors")) {
            NodeJsSpiderService.cachedError = new IllegalStateException("cached failed");
            NodeJsSpiderService.fetchError = new IllegalStateException("fetch failed");
        }
        Object returned = null;
        String result = "returned";
        String thrown = "";
        try {
            kotlin.coroutines.Continuation completion = new ContinuationDouble();
            if (kind.equals("resume")) {
                Class<?> contClass = Class.forName(RESTORE_CONT, true, side);
                Object cont = contClass
                        .getConstructor(modelClass, kotlin.coroutines.Continuation.class)
                        .newInstance(model, completion);
                field(contClass, "label").setInt(cont, 3 | 0x80000000);
                field(contClass, "result").set(cont, kotlin.Unit.INSTANCE);
                field(contClass, "L$0").set(cont, activity);
                field(contClass, "L$1").set(cont, target);
                field(contClass, "L$2").set(cont, current);
                completion = (kotlin.coroutines.Continuation) cont;
                result = "resumed";
            }
            returned = modelClass.getMethod("restorePrevious", activityClass, String.class,
                    String.class, kotlin.coroutines.Continuation.class)
                    .invoke(model, activity, target, current, completion);
        } catch (java.lang.reflect.InvocationTargetException error) {
            Throwable cause = error.getCause();
            thrown = cause == null ? error.toString()
                    : cause.getClass().getName() + "|" + cause.getMessage();
        }
        row.put("returned", render(returned));
        row.put("events", String.valueOf(SchedulerBridge.EVENTS));
        row.put("store", store());
        row.put("result", result);
        row.put("thrown", thrown);
        return row;
    }

    private static Field field(Class<?> type, String name) throws Exception {
        Field field = type.getDeclaredField(name);
        field.setAccessible(true);
        return field;
    }

    private static String store() {
        List<String> rows = new ArrayList<String>();
        for (String key : new TreeSet<String>(Hawk.STORE.keySet())) {
            rows.add(key + "=" + String.valueOf(Hawk.STORE.get(key)));
        }
        return String.valueOf(rows);
    }

    private static String render(Object value) {
        if (value == null) {
            return "null";
        }
        if (value == kotlin.Unit.INSTANCE) {
            return "unit";
        }
        if (value instanceof String) {
            return "'" + value + "'";
        }
        return value.getClass().getName() + ":" + String.valueOf(value);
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
