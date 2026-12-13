import com.github.tvbox.osc.util.HistoryHelper;
import com.orhanobut.hawk.Hawk;
import core.ui.fixture.history.HistoryFlow;
import java.io.File;
import java.io.PrintWriter;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.security.CodeSource;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import sun.misc.Unsafe;

/**
 * Runs the three migrated search-history methods from the exact reference/candidate DEX slice.
 *
 * <p>Hawk, HistoryHelper and MutableStateFlow are doubles; SearchViewModel and SearchUiState are
 * the dissected DEX classes. The replay records store traffic, the CAS attempt count and a full
 * field dump of the published SearchUiState so both sides can be compared field by field.
 */
public final class HistoryHarness {

    private static final String OWNER = "com.github.tvbox.osc.mobile.data.SearchViewModel";
    private static final String STATE = "com.github.tvbox.osc.mobile.data.SearchUiState";
    private static final String TRENDING = "com.github.tvbox.osc.mobile.data.TrendingState";
    private static final String KEY = "search_history";

    private static Unsafe unsafe;
    private static Class<?> owner;
    private static Object model;
    private static HistoryFlow flow;
    private static final List<Object> STEPS = new ArrayList<Object>();

    private HistoryHarness() {
    }

    /** A pre-rendered JSON fragment: emitted verbatim instead of being quoted again. */
    private static final class Raw {
        final String text;

        Raw(String text) {
            this.text = text;
        }
    }

    private static Raw raw(Object value) {
        return new Raw(render(value));
    }

    private static String render(Object value) {
        if (value == null) {
            return "null";
        }
        if (value instanceof Raw) {
            return ((Raw) value).text;
        }
        if (value instanceof String) {
            StringBuilder out = new StringBuilder("\"");
            for (char character : ((String) value).toCharArray()) {
                if (character == '"' || character == '\\') {
                    out.append('\\').append(character);
                } else if (character < 0x20 || character > 0x7e) {
                    out.append(String.format("\\u%04x", (int) character));
                } else {
                    out.append(character);
                }
            }
            return out.append('"').toString();
        }
        if (value instanceof List) {
            List<String> rows = new ArrayList<String>();
            for (Object item : (List<?>) value) {
                rows.add(render(item));
            }
            return "[" + String.join(",", rows) + "]";
        }
        if (value instanceof Map) {
            List<String> rows = new ArrayList<String>();
            for (Map.Entry<?, ?> entry : ((Map<?, ?>) value).entrySet()) {
                rows.add(render(String.valueOf(entry.getKey())) + ":" + render(entry.getValue()));
            }
            return "{" + String.join(",", rows) + "}";
        }
        if (value instanceof Set) {
            List<String> rows = new ArrayList<String>();
            for (Object item : (Set<?>) value) {
                rows.add(render(item));
            }
            Collections.sort(rows);
            return "[" + String.join(",", rows) + "]";
        }
        return String.valueOf(value);
    }

    private static Unsafe unsafe() throws Exception {
        if (unsafe == null) {
            Field field = Unsafe.class.getDeclaredField("theUnsafe");
            field.setAccessible(true);
            unsafe = (Unsafe) field.get(null);
        }
        return unsafe;
    }

    private static File codeSource(Class<?> type) throws Exception {
        CodeSource source = type.getProtectionDomain().getCodeSource();
        if (source == null || source.getLocation() == null) {
            throw new AssertionError(type.getName() + " has no CodeSource");
        }
        return new File(source.getLocation().toURI()).getCanonicalFile();
    }

    private static void set(Class<?> type, Object instance, String name, Object value) throws Exception {
        Field field = type.getDeclaredField(name);
        field.setAccessible(true);
        field.set(instance, value);
    }

    private static Map<String, String> dump(Object state) {
        Map<String, String> rows = new LinkedHashMap<String, String>();
        if (state == null) {
            return rows;
        }
        for (Field field : state.getClass().getDeclaredFields()) {
            if (java.lang.reflect.Modifier.isStatic(field.getModifiers()) || field.getName().equals("$stable")) {
                continue;
            }
            try {
                field.setAccessible(true);
                Object value = field.get(state);
                String rendered;
                if (value == null || value.getClass().getName().startsWith("java.")
                        || value instanceof Number || value instanceof Boolean) {
                    rendered = render(value);
                } else {
                    rendered = "\"" + value.getClass().getSimpleName() + "@" + System.identityHashCode(value) + "\"";
                }
                rows.put(field.getName(), rendered);
            } catch (IllegalAccessException error) {
                throw new IllegalStateException(error);
            }
        }
        return rows;
    }

    private static Object state(List<Object> history) throws Exception {
        Class<?> trending = owner.getClassLoader().loadClass(TRENDING);
        Object empty = trending.getConstructor(boolean.class, boolean.class, List.class)
                .newInstance(Boolean.FALSE, Boolean.FALSE, new ArrayList<Object>());
        return state("", "", false, new ArrayList<Object>(), 0, new LinkedHashMap<Object, Object>(),
                new ArrayList<Object>(), new ArrayList<Object>(history), 0, 0, 0, "", false, empty,
                new ArrayList<Object>(), false, false, new java.util.LinkedHashSet<Object>(), false);
    }

    private static Object state(Object... values) throws Exception {
        Class<?> type = owner.getClassLoader().loadClass(STATE);
        Class<?>[] types = new Class<?>[] {String.class, String.class, boolean.class, List.class,
                int.class, Map.class, List.class, List.class, int.class, int.class, int.class,
                String.class, boolean.class, owner.getClassLoader().loadClass(TRENDING), List.class,
                boolean.class, boolean.class, Set.class, boolean.class};
        for (int index = 0; index < types.length; index++) {
            if (values[index] == null && types[index].isPrimitive()) {
                values[index] = types[index] == boolean.class ? Boolean.FALSE : Integer.valueOf(0);
            }
        }
        return type.getConstructor(types).newInstance(values);
    }

    private static void reset(List<Object> history) throws Exception {
        Hawk.reset();
        HistoryHelper.reset();
        flow = new HistoryFlow(state(history));
        set(owner, model, "_state", flow);
    }

    private static void step(String name, String method, Class<?>[] types, Object... args) throws Exception {
        Object previousState = flow.value;
        Map<String, String> before = dump(flow.value);
        int hawkCalls = Hawk.CALLS.size();
        int events = HistoryHelper.EVENTS.size();
        int attempts = flow.attempts;
        Object returned = null;
        String thrown = null;
        try {
            returned = owner.getMethod(method, types).invoke(model, args);
        } catch (InvocationTargetException error) {
            thrown = error.getCause().getClass().getName();
        }
        Map<String, String> after = dump(flow.value);
        Map<String, Object> changed = new LinkedHashMap<String, Object>();
        for (Map.Entry<String, String> entry : after.entrySet()) {
            String previous = before.get(entry.getKey());
            if (previous == null || !previous.equals(entry.getValue())) {
                Map<String, Object> delta = new LinkedHashMap<String, Object>();
                delta.put("before", new Raw(previous == null ? "\"absent\"" : previous));
                delta.put("after", new Raw(entry.getValue()));
                changed.put(entry.getKey(), delta);
            }
        }
        Map<String, Object> row = new LinkedHashMap<String, Object>();
        row.put("name", new Raw(render(name)));
        row.put("method", new Raw(render(method)));
        row.put("returned", new Raw(render(returned)));
        row.put("thrown", new Raw(render(thrown)));
        row.put("hawkTraffic", new Raw(render(new ArrayList<Object>(Hawk.CALLS.subList(hawkCalls, Hawk.CALLS.size())))));
        row.put("historyEvents",
                new Raw(render(new ArrayList<Object>(HistoryHelper.EVENTS.subList(events, HistoryHelper.EVENTS.size())))));
        row.put("casAttempts", Integer.valueOf(flow.attempts - attempts));
        row.put("statePublished", Boolean.valueOf(flow.value != previousState));
        row.put("store", new Raw(render(new LinkedHashMap<Object, Object>(Hawk.STORE))));
        row.put("changed", changed);
        STEPS.add(row);
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 4) {
            throw new IllegalArgumentException("owner.jar fixture-classes kotlin.jar out.json");
        }
        File jar = new File(args[0]).getCanonicalFile();
        File fixtures = new File(args[1]).getCanonicalFile();
        File kotlinJar = new File(args[2]).getCanonicalFile();
        File out = new File(args[3]).getCanonicalFile();
        if (!kotlinJar.isFile()) {
            throw new IllegalArgumentException("the Kotlin stdlib must be on the replay classpath");
        }
        {
            owner = Class.forName(OWNER, true, HistoryHarness.class.getClassLoader());
            Class<?> hawk = Class.forName("com.orhanobut.hawk.Hawk", false, HistoryHarness.class.getClassLoader());
            Class<?> helper = Class.forName("com.github.tvbox.osc.util.HistoryHelper", false,
                    HistoryHarness.class.getClassLoader());
            Class<?> flowType = Class.forName("core.ui.fixture.history.HistoryFlow", false,
                    HistoryHarness.class.getClassLoader());
            if (!codeSource(owner).equals(jar)) {
                throw new AssertionError("target owner did not load from the converted DEX jar");
            }
            if (!codeSource(hawk).equals(fixtures) || !codeSource(helper).equals(fixtures)
                    || !codeSource(flowType).equals(fixtures)) {
                throw new AssertionError("store/helper/flow doubles did not load from the fixture directory");
            }
            model = unsafe().allocateInstance(owner);
            Class<?>[] none = new Class<?>[0];
            Class<?>[] oneString = new Class<?>[] {String.class};

            reset(new ArrayList<Object>());
            step("empty-read", "searchHistory", none);

            reset(new ArrayList<Object>(Arrays.asList("a", "b", "c")));
            Hawk.STORE.put(KEY, new ArrayList<Object>(Arrays.asList("a", "b", "c")));
            step("read-three", "searchHistory", none);
            step("delete-middle", "deleteHistoryItem", oneString, "b");
            step("delete-missing", "deleteHistoryItem", oneString, "zzz");
            step("read-after-delete", "searchHistory", none);

            reset(new ArrayList<Object>(Arrays.asList("a", "b")));
            Hawk.STORE.put(KEY, new ArrayList<Object>(Arrays.asList("a", "b")));
            flow.failures = 2;
            step("delete-cas-retry", "deleteHistoryItem", oneString, "a");

            reset(new ArrayList<Object>(Arrays.asList("a", "b")));
            Hawk.STORE.put(KEY, new ArrayList<Object>(Arrays.asList("a", "b")));
            step("clear", "clearHistory", none);
            step("read-after-clear", "searchHistory", none);

            reset(new ArrayList<Object>(Arrays.asList("a")));
            Hawk.STORE.put(KEY, new ArrayList<Object>(Arrays.asList("a")));
            step("delete-null-item", "deleteHistoryItem", oneString, (Object) null);

            reset(new ArrayList<Object>());
            Hawk.STORE.put(KEY, "bogus");
            step("read-wrong-store-type", "searchHistory", none);

            StringBuilder json = new StringBuilder("[");
            for (int index = 0; index < STEPS.size(); index++) {
                json.append(index == 0 ? "" : ",").append(render(STEPS.get(index)));
            }
            json.append(']');
            try (PrintWriter writer = new PrintWriter(out, "UTF-8")) {
                writer.println(json);
            }
            System.out.println("PASS steps=" + STEPS.size());
        }
    }
}
