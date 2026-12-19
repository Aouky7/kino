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

import com.orhanobut.hawk.Hawk;
import core.ui.fixture.FakeStateFlow;
import core.ui.fixture.SchedulerBridge;

/**
 * Runs the B9a {@code ApiConfigViewModel} class initializer, constructor and status members
 * against one side JAR.
 *
 * <p>The object is constructed for real, so the released constructor runs: the three state cells
 * (line list, active url, status), the read-only views published beside them, the class-level
 * companion and activation mutex, and the refresh it triggers are compared.  The flow factories
 * and the mutex factory are doubles; {@code Hawk} keeps an in-memory store and the line codec is
 * the shipped one.
 */
public final class ApiConfigHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.ApiConfigViewModel";

    private ApiConfigHarness() {
    }

    public static void main(String[] args) throws Exception {
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(args[1]).toUri().toURL()},
                ApiConfigHarness.class.getClassLoader());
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
            {"clear-status", "clear"},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String kind)
            throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        Hawk.reset();
        if (kind.equals("seeded")) {
            Hawk.put("api_url", "http://api.example/cms");
            List<String> lines = new ArrayList<String>();
            lines.add("First" + "\t" + "http://a.example/1");
            lines.add("Second" + "\t" + "http://b.example/2");
            Hawk.put("api_line_list", lines);
        }
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Object model = modelClass.getConstructor().newInstance();
        String cleared = "not-requested";
        if (kind.equals("clear")) {
            FakeStateFlow status = (FakeStateFlow) field(modelClass, model, "_status");
            status.value = "dirty";
            modelClass.getMethod("clearStatus").invoke(model);
            cleared = value(status);
        }
        row.put("statics", statics(modelClass));
        row.put("cells", cells(modelClass, model));
        row.put("getters", getters(modelClass, model));
        row.put("cleared", cleared);
        row.put("events", String.valueOf(SchedulerBridge.EVENTS));
        row.put("network", String.valueOf(SchedulerBridge.NETWORK));
        row.put("result", "constructed");
        row.put("thrown", "");
        return row;
    }

    private static String statics(Class<?> modelClass) throws Exception {
        List<String> rows = new ArrayList<String>();
        for (String name : new String[]{"$stable", "Companion", "activationMutex"}) {
            Field field = modelClass.getDeclaredField(name);
            field.setAccessible(true);
            Object value = field.get(null);
            rows.add(name + "=" + (value == null ? "null" : value.getClass().getName()
                    + ":" + String.valueOf(value)));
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
        rows.add("statusSameAsCell=" + (field(modelClass, model, "status")
                == field(modelClass, model, "_status")));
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

    private static String value(FakeStateFlow flow) {
        Object value = flow.value;
        if (value == null) {
            return "null";
        }
        if (value instanceof java.util.Collection) {
            return "size:" + ((java.util.Collection<?>) value).size() + ":" + String.valueOf(value);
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
