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

import com.github.tvbox.osc.api.ApiConfig;
import core.ui.fixture.ContinuationDouble;
import core.ui.fixture.SchedulerBridge;
import kotlin.jvm.internal.Ref;

/**
 * Runs the B9b3c {@code activateTraditional} machine against one side JAR.
 *
 * <p>The machine clears the node sites, awaits the node teardown, runs the scripted host config
 * load and, when the loaded config names a spider, the scripted jar load; both awaits are
 * cancellable continuations the shipped callbacks resume synchronously here.  A pre-built
 * continuation covers the jar-resume branch.  No host, jar, node runtime or network code runs.
 */
public final class ApiConfigTraditionalHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.ApiConfigViewModel";
    private static final String ACTIVITY = "android.app.Activity";
    private static final String TRAD_CONT = "com.github.tvbox.osc.mobile.data.ApiConfigViewModel"
            + "$activateTraditional$1";

    private ApiConfigTraditionalHarness() {
    }

    public static void main(String[] args) throws Exception {
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(args[1]).toUri().toURL()},
                ApiConfigTraditionalHarness.class.getClassLoader());
        List<Map<String, String>> rows = new ArrayList<Map<String, String>>();
        for (String[] scenario : SCENARIOS) {
            rows.add(run(side, scenario[0], scenario[1]));
        }
        Files.write(Paths.get(args[0]), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    /** case name, case kind. */
    private static final String[][] SCENARIOS = {
            {"traditional-ok", "ok"},
            {"traditional-spider", "spider"},
            {"traditional-config-fail", "config-fail"},
            {"traditional-jar-fail", "jar-fail"},
            {"traditional-resume-jar", "resume"},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String kind)
            throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        ApiConfig.configOk = true;
        ApiConfig.jarOk = true;
        ApiConfig.spider = "";
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Class<?> activityClass = Class.forName(ACTIVITY, true, side);
        Object model = modelClass.getConstructor().newInstance();
        Object activity = activityClass.getConstructor().newInstance();
        Object returned = null;
        String result = "returned";
        String thrown = "";
        try {
            if (kind.equals("spider")) {
                ApiConfig.spider = "js";
            } else if (kind.equals("config-fail")) {
                ApiConfig.configOk = false;
            } else if (kind.equals("jar-fail")) {
                ApiConfig.spider = "js";
                ApiConfig.jarOk = false;
            } else if (kind.equals("resume")) {
                Class<?> contClass = Class.forName(TRAD_CONT, true, side);
                Object cont = contClass
                        .getConstructor(modelClass, kotlin.coroutines.Continuation.class)
                        .newInstance(model, new ContinuationDouble());
                Ref.ObjectRef holder = new Ref.ObjectRef();
                holder.element = "";
                field(contClass, "label").setInt(cont, 3 | 0x80000000);
                field(contClass, "result").set(cont, Boolean.TRUE);
                field(contClass, "L$0").set(cont, activity);
                field(contClass, "L$1").set(cont, "js");
                field(contClass, "L$2").set(cont, holder);
                returned = modelClass.getMethod("activateTraditional", activityClass,
                        kotlin.coroutines.Continuation.class)
                        .invoke(model, activity, cont);
                result = "resumed";
            }
            if (returned == null && !kind.equals("resume")) {
                returned = modelClass.getMethod("activateTraditional", activityClass,
                        kotlin.coroutines.Continuation.class)
                        .invoke(model, activity, new ContinuationDouble());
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

    private static Field field(Class<?> type, String name) throws Exception {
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