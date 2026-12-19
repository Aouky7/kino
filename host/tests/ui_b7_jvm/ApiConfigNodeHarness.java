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

import com.github.tvbox.osc.mobile.node.NodeJsApiStore;
import com.github.tvbox.osc.mobile.node.NodeJsSpiderService;
import core.ui.fixture.ContinuationDouble;
import core.ui.fixture.SchedulerBridge;

/**
 * Runs the B9b3b {@code ApiConfigViewModel} node members against one side JAR.
 *
 * <p>{@code activateNodeJs} is a real suspend state machine: it marks the api active, awaits the
 * shipped node fetch (scripted here), adopts the preferred source and reports an (ok, message)
 * pair; both the fresh call and a pre-built resumed continuation are exercised.
 * {@code deactivateNode} only hops to the IO dispatcher, which the builder double records.  No
 * node runtime, file system or network code runs.
 */
public final class ApiConfigNodeHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.ApiConfigViewModel";
    private static final String ACTIVITY = "android.app.Activity";
    private static final String NODE_CONT = "com.github.tvbox.osc.mobile.data.ApiConfigViewModel"
            + "$activateNodeJs$1";
    private static final String API_URL = "http://node.example/cache/index.js.md5";

    private ApiConfigNodeHarness() {
    }

    public static void main(String[] args) throws Exception {
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(args[1]).toUri().toURL()},
                ApiConfigNodeHarness.class.getClassLoader());
        List<Map<String, String>> rows = new ArrayList<Map<String, String>>();
        for (String[] scenario : SCENARIOS) {
            rows.add(run(side, scenario[0], scenario[1]));
        }
        Files.write(Paths.get(args[0]), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    /** case name, case kind. */
    private static final String[][] SCENARIOS = {
            {"node-activate-ok", "ok"},
            {"node-activate-preferred", "preferred"},
            {"node-activate-fail", "fail"},
            {"node-activate-fail-null", "fail-null"},
            {"node-activate-resume", "resume"},
            {"deactivate-node", "deactivate"},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String kind)
            throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        NodeJsSpiderService.mergedCount = Integer.valueOf(2);
        NodeJsSpiderService.fetchError = null;
        NodeJsApiStore.preferred = null;
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Class<?> activityClass = Class.forName(ACTIVITY, true, side);
        Object model = modelClass.getConstructor().newInstance();
        Object activity = activityClass.getConstructor().newInstance();
        Object returned = null;
        String result = "returned";
        String thrown = "";
        try {
            if (kind.equals("ok")) {
                returned = modelClass.getMethod("activateNodeJs", activityClass, String.class,
                        kotlin.coroutines.Continuation.class)
                        .invoke(model, activity, API_URL, new ContinuationDouble());
            } else if (kind.equals("preferred")) {
                NodeJsApiStore.preferred = new com.github.tvbox.osc.bean.SourceBean("node-1",
                        "Node one", true);
                returned = modelClass.getMethod("activateNodeJs", activityClass, String.class,
                        kotlin.coroutines.Continuation.class)
                        .invoke(model, activity, API_URL, new ContinuationDouble());
            } else if (kind.equals("fail")) {
                NodeJsSpiderService.fetchError = new IllegalStateException("boom");
                returned = modelClass.getMethod("activateNodeJs", activityClass, String.class,
                        kotlin.coroutines.Continuation.class)
                        .invoke(model, activity, API_URL, new ContinuationDouble());
            } else if (kind.equals("fail-null")) {
                NodeJsSpiderService.fetchError = new IllegalStateException();
                returned = modelClass.getMethod("activateNodeJs", activityClass, String.class,
                        kotlin.coroutines.Continuation.class)
                        .invoke(model, activity, API_URL, new ContinuationDouble());
            } else if (kind.equals("resume")) {
                Class<?> contClass = Class.forName(NODE_CONT, true, side);
                Object cont = contClass
                        .getConstructor(modelClass, kotlin.coroutines.Continuation.class)
                        .newInstance(model, new ContinuationDouble());
                field(contClass, cont, "label").setInt(cont, 1 | 0x80000000);
                field(contClass, cont, "result").set(cont, Integer.valueOf(1));
                field(contClass, cont, "L$0").set(cont, activity);
                field(contClass, cont, "L$1").set(cont, API_URL);
                returned = modelClass.getMethod("activateNodeJs", activityClass, String.class,
                        kotlin.coroutines.Continuation.class)
                        .invoke(model, activity, API_URL, cont);
                result = "resumed";
            } else {
                returned = modelClass.getMethod("deactivateNode",
                        kotlin.coroutines.Continuation.class)
                        .invoke(model, new ContinuationDouble());
                result = "unit";
            }
        } catch (java.lang.reflect.InvocationTargetException error) {
            Throwable cause = error.getCause();
            thrown = cause == null ? error.toString()
                    : cause.getClass().getName() + "|" + cause.getMessage();
        }
        row.put("returned", render(returned));
        row.put("events", String.valueOf(SchedulerBridge.EVENTS));
        row.put("result", result);
        row.put("thrown", thrown);
        return row;
    }

    private static Field field(Class<?> type, Object instance, String name) throws Exception {
        Field field = type.getDeclaredField(name);
        field.setAccessible(true);
        return field;
    }

    private static String render(Object value) {
        if (value == null) {
            return "null";
        }
        if (value == kotlin.Unit.INSTANCE) {
            return "unit";
        }
        if (value instanceof kotlin.Pair) {
            kotlin.Pair pair = (kotlin.Pair) value;
            return "(" + render(pair.getFirst()) + ", " + render(pair.getSecond()) + ")";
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