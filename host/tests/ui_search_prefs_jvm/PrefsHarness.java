import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.mobile.data.SourceVisibilityKt;
import com.orhanobut.hawk.Hawk;
import core.ui.fixture.prefs.PrefsFlow;
import java.io.File;
import java.io.PrintWriter;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Modifier;
import java.security.CodeSource;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import sun.misc.Unsafe;

/**
 * Runs the six frozen source-blocking / view-preference methods from the exact reference or
 * candidate DEX slice.
 *
 * <p>Hawk, ApiConfig, SourceVisibilityKt and MutableStateFlow are doubles; SearchViewModel and
 * SearchUiState are the dissected DEX classes. The replay records store traffic, api/visibility
 * consults, the CAS attempt count and a full field dump of the published SearchUiState so both
 * sides can be compared field by field.
 */
public final class PrefsHarness {

    private static final String OWNER = "com.github.tvbox.osc.mobile.data.SearchViewModel";
    private static final String STATE = "com.github.tvbox.osc.mobile.data.SearchUiState";
    private static final String TRENDING = "com.github.tvbox.osc.mobile.data.TrendingState";
    private static final String BLOCKED = "mobile_search_blocked_sources";
    private static final String ONLY_DEFAULT = "mobile_search_only_default";
    private static final String TRENDING_MODE = "mobile_trending_view_mode";
    private static final String RESULT_MODE = "mobile_search_view_mode";

    private static Unsafe unsafe;
    private static Class<?> owner;
    private static Object model;
    private static PrefsFlow flow;
    private static final List<Object> STEPS = new ArrayList<Object>();

    private PrefsHarness() {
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
            if (Modifier.isStatic(field.getModifiers()) || field.getName().equals("$stable")) {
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

    private static Object state(List<Object> history, Set<Object> blocked, boolean onlyDefault,
                               int trendingMode, int resultMode) throws Exception {
        Class<?> trending = owner.getClassLoader().loadClass(TRENDING);
        Object empty = trending.getConstructor(boolean.class, boolean.class, List.class)
                .newInstance(Boolean.FALSE, Boolean.FALSE, new ArrayList<Object>());
        Class<?> type = owner.getClassLoader().loadClass(STATE);
        Class<?>[] types = new Class<?>[] {String.class, String.class, boolean.class, List.class,
                int.class, Map.class, List.class, List.class, int.class, int.class, int.class,
                String.class, boolean.class, trending, List.class, boolean.class, boolean.class,
                Set.class, boolean.class};
        Object[] values = new Object[] {"kw", "in", Boolean.FALSE, new ArrayList<Object>(), 0,
                new LinkedHashMap<Object, Object>(), new ArrayList<Object>(),
                new ArrayList<Object>(history), 0, Integer.valueOf(trendingMode), Integer.valueOf(resultMode),
                "", Boolean.FALSE, empty, new ArrayList<Object>(), Boolean.FALSE, Boolean.FALSE,
                blocked, Boolean.valueOf(onlyDefault)};
        return type.getConstructor(types).newInstance(values);
    }

    private static void reset(List<Object> history, Set<Object> blocked, boolean onlyDefault,
                              int trendingMode, int resultMode) throws Exception {
        Hawk.reset();
        ApiConfig.reset();
        SourceVisibilityKt.reset();
        flow = new PrefsFlow(state(history, blocked, onlyDefault, trendingMode, resultMode));
        set(owner, model, "_state", flow);
    }

    private static void store(String key, Object value) {
        Hawk.STORE.put(key, value);
    }

    private static void sources(SourceBean... beans) {
        ApiConfig.SOURCES = new ArrayList<SourceBean>(Arrays.asList(beans));
    }

    private static void step(String name, String method, Class<?>[] types, Object... args) throws Exception {
        Object previousState = flow.value;
        Map<String, String> before = dump(flow.value);
        int hawkCalls = Hawk.CALLS.size();
        int apiCalls = ApiConfig.CALLS;
        int visibilityCalls = SourceVisibilityKt.CALLS.size();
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
        row.put("apiCalls", Integer.valueOf(ApiConfig.CALLS - apiCalls));
        row.put("visibilityCalls",
                new Raw(render(new ArrayList<Object>(SourceVisibilityKt.CALLS.subList(visibilityCalls, SourceVisibilityKt.CALLS.size())))));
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
        owner = Class.forName(OWNER, true, PrefsHarness.class.getClassLoader());
        Class<?> hawk = Class.forName("com.orhanobut.hawk.Hawk", false, PrefsHarness.class.getClassLoader());
        Class<?> api = Class.forName("com.github.tvbox.osc.api.ApiConfig", false, PrefsHarness.class.getClassLoader());
        Class<?> visibility = Class.forName("com.github.tvbox.osc.mobile.data.SourceVisibilityKt", false,
                PrefsHarness.class.getClassLoader());
        Class<?> flowType = Class.forName("core.ui.fixture.prefs.PrefsFlow", false,
                PrefsHarness.class.getClassLoader());
        if (!codeSource(owner).equals(jar)) {
            throw new AssertionError("target owner did not load from the converted DEX jar");
        }
        if (!codeSource(hawk).equals(fixtures) || !codeSource(api).equals(fixtures)
                || !codeSource(visibility).equals(fixtures) || !codeSource(flowType).equals(fixtures)) {
            throw new AssertionError("store/api/filter/flow doubles did not load from the fixture directory");
        }
        model = unsafe().allocateInstance(owner);
        Class<?>[] none = new Class<?>[0];
        Class<?>[] oneString = new Class<?>[] {String.class};
        Class<?>[] oneBool = new Class<?>[] {boolean.class};
        Class<?>[] oneInt = new Class<?>[] {int.class};
        Set<Object> emptySet = new LinkedHashSet<Object>();

        reset(new ArrayList<Object>(), emptySet, false, 0, 0);
        step("blocked-empty", "blockedSources", none);

        reset(new ArrayList<Object>(), emptySet, false, 0, 0);
        store(BLOCKED, new ArrayList<Object>(Arrays.asList("a", "b", "c")));
        step("blocked-three", "blockedSources", none);

        reset(new ArrayList<Object>(), emptySet, false, 0, 0);
        store(BLOCKED, null);
        step("blocked-null-store", "blockedSources", none);

        reset(new ArrayList<Object>(), emptySet, false, 0, 0);
        store(BLOCKED, new ArrayList<Object>());
        step("toggle-block-add", "toggleSourceBlocked", oneString, "a");

        reset(new ArrayList<Object>(), new LinkedHashSet<Object>(Arrays.asList("a", "b")), false, 0, 0);
        store(BLOCKED, new ArrayList<Object>(Arrays.asList("a", "b")));
        step("toggle-block-remove", "toggleSourceBlocked", oneString, "a");

        reset(new ArrayList<Object>(), new LinkedHashSet<Object>(), false, 0, 0);
        store(BLOCKED, new ArrayList<Object>());
        flow.failures = 2;
        step("toggle-block-cas-retry", "toggleSourceBlocked", oneString, "b");

        reset(new ArrayList<Object>(), emptySet, false, 0, 0);
        store(BLOCKED, new ArrayList<Object>());
        step("toggle-null-key", "toggleSourceBlocked", oneString, (Object) null);

        reset(new ArrayList<Object>(), emptySet, false, 0, 0);
        sources(new SourceBean("s1", 0), new SourceBean("s2", 0), new SourceBean("s3", 1));
        step("set-all-blocked", "setAllSourcesBlocked", oneBool, Boolean.TRUE);

        reset(new ArrayList<Object>(), new LinkedHashSet<Object>(Arrays.asList("s1", "s2")), false, 0, 0);
        sources(new SourceBean("s1", 0), new SourceBean("s2", 0));
        step("set-all-unblocked", "setAllSourcesBlocked", oneBool, Boolean.FALSE);

        reset(new ArrayList<Object>(), emptySet, false, 0, 0);
        ApiConfig.THROWS = true;
        step("set-all-api-throws", "setAllSourcesBlocked", oneBool, Boolean.TRUE);

        reset(new ArrayList<Object>(), emptySet, false, 0, 0);
        sources(new SourceBean("s1", 0));
        flow.failures = 1;
        step("set-all-cas-retry", "setAllSourcesBlocked", oneBool, Boolean.TRUE);

        reset(new ArrayList<Object>(), emptySet, false, 0, 0);
        step("set-only-default-true", "setOnlyDefaultSource", oneBool, Boolean.TRUE);
        step("set-only-default-false", "setOnlyDefaultSource", oneBool, Boolean.FALSE);

        reset(new ArrayList<Object>(), emptySet, false, 0, 0);
        step("set-trending-mode", "setTrendingViewMode", oneInt, Integer.valueOf(2));

        reset(new ArrayList<Object>(), emptySet, false, 0, 0);
        step("toggle-result-view-0", "toggleResultViewMode", none);
        step("toggle-result-view-1", "toggleResultViewMode", none);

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
