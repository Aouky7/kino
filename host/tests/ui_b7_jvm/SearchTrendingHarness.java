import java.lang.reflect.Constructor;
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
import sun.misc.Unsafe;

import com.github.tvbox.osc.mobile.data.SearchViewModelKt;
import core.ui.fixture.FakeStateFlow;
import core.ui.fixture.SchedulerBridge;

/**
 * Runs the B7e {@code SearchViewModel.fetchTrending} dispatcher against one side JAR.
 *
 * <p>The view model is allocated with {@link Unsafe}; the board fetchers it calls are the shipped
 * bodies, so their HTTP entry point is replaced by the {@code SearchViewModelKt} double, which
 * serves a scripted JSON payload through the real {@code org.json} implementation.  Each case
 * records the produced groups (key, label, item count and the first item's fields), the requested
 * URLs and the throwable.
 */
public final class SearchTrendingHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.SearchViewModel";
    private static final String STATE = "com.github.tvbox.osc.mobile.data.SearchUiState";
    private static Unsafe unsafe;

    private SearchTrendingHarness() {
    }

    public static void main(String[] args) throws Exception {
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true);
        unsafe = (Unsafe) field.get(null);
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(args[1]).toUri().toURL()},
                SearchTrendingHarness.class.getClassLoader());
        List<Map<String, String>> rows = new ArrayList<Map<String, String>>();
        for (String[] scenario : SCENARIOS) {
            rows.add(run(side, scenario[0], Integer.parseInt(scenario[1]), scenario[2],
                    "throw".equals(scenario[3])));
        }
        Files.write(Paths.get(args[0]), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    /** case name, category, payload kind (empty|douban-3|douban-80), "throw" to fail the HTTP. */
    private static final String[][] SCENARIOS = {
            {"boards-empty", "1", "empty", ""},
            {"douban-three", "2", "douban-3", ""},
            {"douban-capped", "3", "douban-80", ""},
            {"boards-throw", "1", "empty", "throw"},
    };

    private static Map<String, String> run(URLClassLoader side, String name, int category,
            String payload, boolean throwing) throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        SearchViewModelKt.script(payload(payload), throwing);
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Object model = unsafe.allocateInstance(modelClass);
        seed(modelClass, model);
        Class<?> stateClass = Class.forName(STATE, true, side);
        set(modelClass, model, "_state", new FakeStateFlow(newState(stateClass, side)));
        String thrown = "";
        Object result = null;
        try {
            result = model.getClass().getMethod("fetchTrending", int.class).invoke(model, category);
        } catch (Throwable error) {
            thrown = describe(error);
        }
        row.put("groups", describeGroups(result));
        row.put("network", String.valueOf(SchedulerBridge.NETWORK));
        row.put("thrown", thrown);
        return row;
    }

    private static String payload(String kind) {
        if (kind.equals("empty")) {
            return "{}";
        }
        int count = kind.equals("douban-80") ? 80 : 3;
        StringBuilder text = new StringBuilder("{\"subject_collection_items\":[");
        for (int i = 0; i < count; i++) {
            if (i > 0) {
                text.append(',');
            }
            text.append("{\"title\":\"Item ").append(i)
                    .append("\",\"rating\":{\"value\":").append(8 + (i % 10) / 10.0)
                    .append(",\"count\":").append(120 + i)
                    .append("},\"cover\":{\"url\":\"https://img.example/").append(i)
                    .append("\"},\"pic\":{\"large\":\"https://img.example/l/").append(i)
                    .append("\",\"normal\":\"https://img.example/n/").append(i)
                    .append("\"},\"card_subtitle\":\"sub ").append(i).append("\"}");
        }
        return text.append("]}").toString();
    }

    private static String describeGroups(Object result) throws Exception {
        if (result == null) {
            return "null";
        }
        List<String> groups = new ArrayList<String>();
        for (Object group : (List) result) {
            StringBuilder text = new StringBuilder();
            text.append(field(group, "key")).append('/').append(field(group, "label"))
                    .append('/');
            List items = (List) field(group, "items");
            text.append(items.size());
            if (!items.isEmpty()) {
                Object item = items.get(0);
                text.append('/').append(field(item, "title"))
                        .append('|').append(field(item, "pv"))
                        .append('|').append(field(item, "upinfo"))
                        .append('|').append(field(item, "cover"))
                        .append('|').append(field(item, "comment"));
            }
            groups.add(text.toString());
        }
        return String.valueOf(groups);
    }

    private static Object field(Object target, String name) throws Exception {
        Field field = target.getClass().getDeclaredField(name);
        field.setAccessible(true);
        return field.get(target);
    }

    private static String describe(Throwable error) {
        Throwable cause = error;
        while (cause instanceof java.lang.reflect.InvocationTargetException
                && cause.getCause() != null) {
            cause = cause.getCause();
        }
        return cause.getClass().getName() + ": " + String.valueOf(cause.getMessage());
    }

    private static Object newState(Class<?> stateClass, URLClassLoader side) throws Exception {
        Class<?> trendingClass = Class.forName(STATE.replace("SearchUiState", "TrendingState"),
                true, side);
        Object trending = trendingClass.getConstructor(boolean.class, boolean.class, List.class)
                .newInstance(false, false, new ArrayList<String>());
        List<String> empty = new ArrayList<String>();
        Map<String, Object> results = new LinkedHashMap<String, Object>();
        java.util.Set<String> blocked = new java.util.HashSet<String>();
        Constructor<?> ctor = stateClass.getConstructor(String.class, String.class, boolean.class,
                List.class, int.class, Map.class, List.class, List.class, int.class, int.class,
                int.class, String.class, boolean.class, trendingClass, List.class, boolean.class,
                boolean.class, java.util.Set.class, boolean.class);
        return ctor.newInstance("typed-input", "chosen-keyword", false, empty, 0, results, empty,
                empty, 0, 0, 1, "group-a", false, trending, empty, false, false, blocked, false);
    }

    private static void seed(Class<?> modelClass, Object model) throws Exception {
        for (Field field : modelClass.getDeclaredFields()) {
            if (java.lang.reflect.Modifier.isStatic(field.getModifiers())) {
                continue;
            }
            field.setAccessible(true);
            if (field.get(model) != null) {
                continue;
            }
            Class<?> type = field.getType();
            if (type == java.util.Map.class) {
                field.set(model, new java.util.HashMap());
            } else if (type == java.util.Set.class) {
                field.set(model, new java.util.HashSet());
            } else if (type == java.util.List.class) {
                field.set(model, new java.util.ArrayList());
            } else if (type == java.util.concurrent.atomic.AtomicInteger.class) {
                field.set(model, new java.util.concurrent.atomic.AtomicInteger(0));
            } else if (type == java.util.HashMap.class) {
                field.set(model, new java.util.HashMap<String, Object>());
            }
        }
    }

    private static void set(Class<?> modelClass, Object model, String name, Object value)
            throws Exception {
        Field field = modelClass.getDeclaredField(name);
        field.setAccessible(true);
        field.set(model, value);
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