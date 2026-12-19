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
            rows.add(run(side, scenario[0], scenario[1], Integer.parseInt(scenario[2]),
                    scenario[3], "throw".equals(scenario[4])));
        }
        Files.write(Paths.get(args[0]), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    /** case name, method, category, payload kind, "throw" to fail the HTTP helper. */
    private static final String[][] SCENARIOS = {
            {"douban-three", "fetchDoubanTrending", "2", "douban-3", ""},
            {"douban-capped", "fetchDoubanTrending", "3", "douban-80", ""},
            {"douban-cover-fallback", "fetchDoubanTrending", "1", "douban-cover", ""},
            {"douban-no-rating", "fetchDoubanTrending", "2", "douban-no-rating", ""},
            {"douban-empty-payload", "fetchDoubanTrending", "1", "empty", ""},
            {"douban-bad-category", "fetchDoubanTrending", "9", "douban-3", ""},
            {"douban-http-fails", "fetchDoubanTrending", "1", "douban-3", "throw"},
            {"komect-three", "fetchKomectTrending", "1", "komect-3", ""},
            {"komect-bad-recode", "fetchKomectTrending", "1", "komect-bad-recode", ""},
            {"komect-no-items", "fetchKomectTrending", "1", "komect-no-items", ""},
            {"komect-empty-title", "fetchKomectTrending", "4", "komect-empty-title", ""},
            {"komect-bad-category", "fetchKomectTrending", "5", "komect-3", ""},
            {"komect-http-fails", "fetchKomectTrending", "1", "komect-3", "throw"},
            {"quark-three", "fetchQuarkTrending", "1", "quark-3", ""},
            {"quark-empty-title", "fetchQuarkTrending", "2", "quark-empty-title", ""},
            {"quark-no-item", "fetchQuarkTrending", "3", "empty", ""},
            {"quark-bad-category", "fetchQuarkTrending", "9", "quark-3", ""},
            {"quark-http-fails", "fetchQuarkTrending", "1", "quark-3", "throw"},
            {"dispatch-douban", "fetchTrending", "2", "douban-3", ""},
            {"dispatch-komect", "fetchTrending", "1", "komect-3", ""},
            {"dispatch-quark", "fetchTrending", "3", "quark-3", ""},
            {"dispatch-empty", "fetchTrending", "1", "empty", ""},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String method,
            int category, String payload, boolean throwing) throws Exception {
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
            result = model.getClass().getMethod(method, int.class).invoke(model, category);
        } catch (Throwable error) {
            thrown = describe(error);
        }
        row.put("result", describeResult(result));
        row.put("network", String.valueOf(SchedulerBridge.NETWORK));
        row.put("thrown", thrown);
        return row;
    }

    private static String payload(String kind) {
        if (kind.equals("empty")) {
            return "{}";
        }
        if (kind.startsWith("douban")) {
            return doubanPayload(kind);
        }
        if (kind.startsWith("komect")) {
            return komectPayload(kind);
        }
        return quarkPayload(kind);
    }

    private static String doubanPayload(String kind) {
        int count = kind.equals("douban-80") ? 80 : 3;
        StringBuilder text = new StringBuilder("{\"subject_collection_items\":[");
        for (int i = 0; i < count; i++) {
            if (i > 0) {
                text.append(',');
            }
            text.append("{\"title\":\"Item ").append(i).append("\"");
            if (!kind.equals("douban-no-rating")) {
                text.append(",\"rating\":{\"value\":").append(8 + (i % 10) / 10.0)
                        .append(",\"count\":").append(120 + i).append('}');
            }
            if (kind.equals("douban-cover")) {
                // i=0: cover.url present; i=1: only pic.large; i=2: only pic.normal
                if (i == 0) {
                    text.append(",\"cover\":{\"url\":\"https://img.example/0\"}");
                } else if (i == 1) {
                    text.append(",\"pic\":{\"large\":\"https://img.example/l/1\"}");
                } else {
                    text.append(",\"pic\":{\"normal\":\"https://img.example/n/2\"}");
                }
            } else {
                text.append(",\"cover\":{\"url\":\"https://img.example/").append(i).append("\"}")
                        .append(",\"pic\":{\"large\":\"https://img.example/l/").append(i)
                        .append("\",\"normal\":\"https://img.example/n/").append(i).append("\"}");
            }
            text.append(",\"card_subtitle\":\"sub ").append(i).append("\"}");
        }
        return text.append("]}").toString();
    }

    private static String komectPayload(String kind) {
        if (kind.equals("komect-bad-recode")) {
            return "{\"recode\":0,\"data\":{\"items\":[{\"contentInfoList\":[]}]}}";
        }
        if (kind.equals("komect-no-items")) {
            return "{\"recode\":1,\"data\":{}}";
        }
        int count = kind.equals("komect-empty-title") ? 3 : 3;
        StringBuilder list = new StringBuilder("[");
        for (int i = 0; i < count; i++) {
            if (i > 0) {
                list.append(',');
            }
            String title = kind.equals("komect-empty-title") && i == 1 ? "" : "KItem " + i;
            list.append("{\"dpContentName\":\"").append(title)
                    .append("\",\"dpContentPicUrl\":\"https://img.example/k").append(i)
                    .append("\",\"dpPlayCount\":").append(1200 * (i + 1))
                    .append(",\"dpContentShortDesc\":\"kdesc ").append(i).append("\"}");
        }
        list.append("]");
        return "{\"recode\":1,\"data\":{\"items\":[{\"contentInfoList\":" + list + "}]}}";
    }

    private static String quarkPayload(String kind) {
        if (kind.equals("quark-no-item")) {
            return "{}";
        }
        int count = 3;
        StringBuilder list = new StringBuilder("[");
        for (int i = 0; i < count; i++) {
            if (i > 0) {
                list.append(',');
            }
            String title = kind.equals("quark-empty-title") && i == 2 ? "" : "QItem " + i;
            list.append("{\"title\":\"").append(title)
                    .append("\",\"src\":\"https://img.example/q").append(i)
                    .append("\",\"hot_score\":").append(2300 + i * 10)
                    .append(",\"episode_count\":\"ep ").append(i).append("\"}");
        }
        list.append("]");
        return "{\"item\":" + list + "}";
    }

    private static String describeResult(Object result) throws Exception {
        if (result == null) {
            return "null";
        }
        List<String> rows = new ArrayList<String>();
        for (Object element : (List) result) {
            rows.add(describeElement(element));
        }
        return String.valueOf(rows);
    }

    /** A TrendingGroup is described by its key, label and item rows; a TrendingItem by its fields. */
    private static String describeElement(Object element) throws Exception {
        if (hasField(element.getClass(), "key")) {
            StringBuilder text = new StringBuilder();
            text.append(field(element, "key")).append('/').append(field(element, "label"))
                    .append('/');
            List items = (List) field(element, "items");
            text.append(items.size());
            if (!items.isEmpty()) {
                text.append('/').append(describeItem(items.get(0)));
            }
            return text.toString();
        }
        return describeItem(element);
    }

    private static String describeItem(Object item) throws Exception {
        return String.valueOf(field(item, "title")) + '|' + field(item, "cover") + '|'
                + field(item, "pv") + '|' + field(item, "comment") + '|' + field(item, "upinfo");
    }

    private static boolean hasField(Class<?> type, String name) {
        try {
            type.getDeclaredField(name);
            return true;
        } catch (NoSuchFieldException error) {
            return false;
        }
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