import core.ui.fixture.aggregate.AggregateFlow;
import core.ui.fixture.aggregate.SearchItem;
import core.ui.fixture.aggregate.TracingOrderMap;
import java.io.File;
import java.io.PrintWriter;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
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
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.concurrent.atomic.AtomicInteger;
import kotlin.Pair;
import kotlin.TuplesKt;
import sun.misc.Unsafe;

/**
 * Runs the aggregate publish seam ({@code SearchViewModel.publishResult}) from the exact
 * reference/candidate DEX slice.
 *
 * <p>{@code SearchViewModel}, {@code SearchTask}, {@code SearchUiState}, {@code SourceSearchEntry},
 * {@code TrendingState} and the sorting comparator are the dissected DEX classes: the CAS loop, the
 * tab de-duplication, the item filter and the comparator all execute real bytecode. The flow the
 * publish is written through, its {@code resultOrder} table and the carried items are doubles.
 *
 * <p>Every step records the full nineteen-field {@code SearchUiState} after the publish, the exact
 * field delta, the order table, the order counter, the CAS trace and the keys the comparator looked
 * up, so a wrong aggregate shows up as a field difference rather than a crash.
 */
public final class AggregateHarness {

    private static final String OWNER = "com.github.tvbox.osc.mobile.data.SearchViewModel";
    private static final String STATE = "com.github.tvbox.osc.mobile.data.SearchUiState";
    private static final String ENTRY = "com.github.tvbox.osc.mobile.data.SourceSearchEntry";
    private static final String TASK = "com.github.tvbox.osc.mobile.data.SearchViewModel$SearchTask";
    private static final String TRENDING = "com.github.tvbox.osc.mobile.data.TrendingState";
    private static final String PUBLISH =
            "publishResult(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;Ljava/util/List;)V";

    private static Unsafe unsafe;
    private static Class<?> owner;
    private static Class<?> stateType;
    private static Class<?> entryType;
    private static Class<?> taskType;
    private static Class<?> trendingType;
    private static Method publish;
    private static Method entryName;
    private static Method entryLoading;
    private static Method entryItems;
    private static Method trendingLoading;
    private static Method trendingError;
    private static Method trendingGroups;
    private static Object model;
    private static AggregateFlow flow;
    private static TracingOrderMap orderMap;
    private static AtomicInteger counter;
    private static final List<Object> STEPS = new ArrayList<Object>();

    private AggregateHarness() {
    }

    /** A pre-rendered JSON fragment: emitted verbatim instead of being quoted again. */
    private static final class Raw {
        final String text;

        Raw(String text) {
            this.text = text;
        }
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

    private static List<Object> items(String source, String... ids) {
        List<Object> list = new ArrayList<Object>();
        for (String id : ids) {
            list.add(new SearchItem(source, id));
        }
        return list;
    }

    private static Object pair(Object key, Object name) {
        return TuplesKt.to(key, name);
    }

    private static Object entry(String key, String name, List<Object> items) throws Exception {
        return entryType.getConstructor(String.class, String.class, boolean.class, List.class)
                .newInstance(key, name, Boolean.FALSE, items);
    }

    /** Field values of one {@code SearchUiState}; only the three aggregate fields are inspected deeply. */
    private static Object fieldValue(String name, Object value) throws Exception {
        if (name.equals("results")) {
            Map<String, Object> rows = new TreeMap<String, Object>();
            for (Map.Entry<?, ?> source : ((Map<?, ?>) value).entrySet()) {
                Object carried = source.getValue();
                List<Object> cell = new ArrayList<Object>();
                cell.add(String.valueOf(entryName.invoke(carried)));
                cell.add(Boolean.valueOf(((Boolean) entryLoading.invoke(carried)).booleanValue()));
                cell.add(texts((List<?>) entryItems.invoke(carried)));
                rows.put(String.valueOf(source.getKey()), cell);
            }
            return rows;
        }
        if (name.equals("tabs")) {
            List<Object> rows = new ArrayList<Object>();
            for (Object tab : (List<?>) value) {
                Pair<?, ?> pair = (Pair<?, ?>) tab;
                rows.add(Arrays.asList(String.valueOf(pair.getFirst()), String.valueOf(pair.getSecond())));
            }
            return rows;
        }
        if (name.equals("aggregated")) {
            return texts((List<?>) value);
        }
        if (name.equals("trending")) {
            Map<String, Object> rows = new TreeMap<String, Object>();
            rows.put("error", Boolean.valueOf(((Boolean) trendingError.invoke(value)).booleanValue()));
            rows.put("groups", texts((List<?>) trendingGroups.invoke(value)));
            rows.put("loading", Boolean.valueOf(((Boolean) trendingLoading.invoke(value)).booleanValue()));
            return rows;
        }
        if (value instanceof Set) {
            List<Object> sorted = new ArrayList<Object>();
            for (Object item : (Set<?>) value) {
                sorted.add(String.valueOf(item));
            }
            Collections.sort(sorted, (left, right) -> String.valueOf(left).compareTo(String.valueOf(right)));
            return sorted;
        }
        return value;
    }

    private static List<Object> texts(List<?> values) {
        List<Object> rows = new ArrayList<Object>();
        for (Object value : values) {
            rows.add(String.valueOf(value));
        }
        return rows;
    }

    private static Map<String, Object> dump(Object state) throws Exception {
        Map<String, Object> rows = new TreeMap<String, Object>();
        if (state == null) {
            return rows;
        }
        for (Field field : stateType.getDeclaredFields()) {
            if (Modifier.isStatic(field.getModifiers()) || field.getName().equals("$stable")) {
                continue;
            }
            field.setAccessible(true);
            rows.put(field.getName(), fieldValue(field.getName(), field.get(state)));
        }
        return rows;
    }

    /** The nineteen-field state a case starts from; every case may override any of them. */
    private static final class Spec {
        String input = "iron";
        String keyword = "iron";
        boolean searching = true;
        List<Object> tabs = new ArrayList<Object>();
        int selectedTab = 1;
        Map<Object, Object> results = new LinkedHashMap<Object, Object>();
        List<Object> aggregated = new ArrayList<Object>();
        List<Object> history = new ArrayList<Object>(Arrays.asList("h1", "h2"));
        int resultViewMode = 0;
        int trendingViewMode = 0;
        int trendingCat = 3;
        String trendingGroupKey = "kg";
        boolean trendingSwitching = true;
        boolean trendLoading = false;
        boolean trendError = false;
        List<Object> trendGroups = new ArrayList<Object>();
        List<Object> suggestions = new ArrayList<Object>(Arrays.asList("sug1"));
        boolean suggestionsLoading = false;
        boolean showSuggestions = true;
        Set<Object> blocked = new LinkedHashSet<Object>(Arrays.asList("srcBlocked"));
        boolean onlyDefaultSource = false;
    }

    private static Object state(Spec spec) throws Exception {
        Object trending = trendingType.getConstructor(boolean.class, boolean.class, List.class)
                .newInstance(spec.trendLoading, spec.trendError, spec.trendGroups);
        Class<?>[] types = new Class<?>[] {String.class, String.class, boolean.class, List.class,
                int.class, Map.class, List.class, List.class, int.class, int.class, int.class,
                String.class, boolean.class, trendingType, List.class, boolean.class, boolean.class,
                Set.class, boolean.class};
        return stateType.getConstructor(types).newInstance(spec.input, spec.keyword, spec.searching,
                spec.tabs, spec.selectedTab, spec.results, spec.aggregated, spec.history,
                spec.resultViewMode, spec.trendingViewMode, spec.trendingCat, spec.trendingGroupKey,
                spec.trendingSwitching, trending, spec.suggestions, spec.suggestionsLoading,
                spec.showSuggestions, spec.blocked, spec.onlyDefaultSource);
    }

    private static Map<Object, Object> order(Object... pairs) {
        Map<Object, Object> rows = new LinkedHashMap<Object, Object>();
        for (int index = 0; index < pairs.length; index += 2) {
            rows.put(pairs[index], pairs[index + 1]);
        }
        return rows;
    }

    private static void reset(Object initial, Map<Object, Object> seeded, int seedCounter)
            throws Exception {
        flow = new AggregateFlow(initial);
        orderMap = new TracingOrderMap();
        orderMap.putAll(seeded);
        orderMap.lookups.clear();
        counter = new AtomicInteger(seedCounter);
        if (model == null) {
            model = unsafe().allocateInstance(owner);
        }
        set(owner, model, "_state", flow);
        set(owner, model, "resultOrder", orderMap);
        set(owner, model, "orderCounter", counter);
    }

    private static void step(String name, String sourceKey, String sourceName, List<Object> carried)
            throws Exception {
        Object previous = flow.value;
        Map<String, Object> before = dump(previous);
        int attempts = flow.attempts;
        int trace = flow.trace.size();
        int lookups = orderMap.lookups.size();
        Object task = taskType.getConstructor(String.class, String.class, String.class, String.class)
                .newInstance(sourceKey, sourceName, "word", "token");
        Object returned = null;
        String thrown = null;
        try {
            returned = publish.invoke(model, new Object[] {task, carried});
        } catch (InvocationTargetException error) {
            thrown = error.getCause().getClass().getName();
            error.getCause().printStackTrace();
        }
        Map<String, Object> after = dump(flow.value);
        Map<String, Object> changed = new TreeMap<String, Object>();
        for (Map.Entry<String, Object> field : after.entrySet()) {
            if (!before.containsKey(field.getKey()) || !before.get(field.getKey()).equals(field.getValue())) {
                Map<String, Object> delta = new LinkedHashMap<String, Object>();
                Object prior = before.containsKey(field.getKey()) ? before.get(field.getKey()) : "absent";
                delta.put("before", new Raw(render(prior)));
                delta.put("after", new Raw(render(field.getValue())));
                changed.put(field.getKey(), delta);
            }
        }
        List<String> compared = new ArrayList<String>(new TreeSet<String>(orderMap.since(lookups)));
        Map<String, Object> order = new TreeMap<String, Object>();
        for (Map.Entry<?, ?> row : orderMap.entrySet()) {
            order.put(String.valueOf(row.getKey()), row.getValue());
        }
        Map<String, Object> step = new LinkedHashMap<String, Object>();
        step.put("name", new Raw(render(name)));
        step.put("method", new Raw(render(PUBLISH)));
        step.put("taskKey", new Raw(render(sourceKey)));
        step.put("taskName", new Raw(render(sourceName)));
        step.put("items", new Raw(render(carried == null ? null : texts(carried))));
        step.put("returned", new Raw(render(returned)));
        step.put("thrown", new Raw(render(thrown)));
        step.put("statePublished", Boolean.valueOf(flow.value != previous));
        step.put("casAttempts", Integer.valueOf(flow.attempts - attempts));
        step.put("casTrace", new Raw(render(flow.trace.subList(trace, flow.trace.size()))));
        step.put("orderCounter", Integer.valueOf(counter.get()));
        step.put("resultOrder", new Raw(render(order)));
        step.put("sortLookups", new Raw(render(new ArrayList<Object>(compared))));
        step.put("sortLookupCount", Integer.valueOf(orderMap.since(lookups).size()));
        step.put("state", new Raw(render(after)));
        step.put("changed", new Raw(render(changed)));
        STEPS.add(step);
    }

    private static void load(File jar, File fixtures) throws Exception {
        ClassLoader loader = AggregateHarness.class.getClassLoader();
        owner = Class.forName(OWNER, true, loader);
        stateType = Class.forName(STATE, true, loader);
        entryType = Class.forName(ENTRY, true, loader);
        taskType = Class.forName(TASK, true, loader);
        trendingType = Class.forName(TRENDING, true, loader);
        Class<?> comparator = Class.forName(OWNER + "$publishResult$lambda$1$$inlined$sortedBy$1",
                false, loader);
        Class<?> flowType = Class.forName("core.ui.fixture.aggregate.AggregateFlow", false, loader);
        Class<?> mapType = Class.forName("core.ui.fixture.aggregate.TracingOrderMap", false, loader);
        Class<?> itemType = Class.forName("core.ui.fixture.aggregate.SearchItem", false, loader);
        if (!codeSource(owner).equals(jar) || !codeSource(comparator).equals(jar)
                || !codeSource(stateType).equals(jar) || !codeSource(entryType).equals(jar)
                || !codeSource(trendingType).equals(jar) || !codeSource(taskType).equals(jar)) {
            throw new AssertionError("slice classes did not load from the converted DEX jar");
        }
        if (!codeSource(flowType).equals(fixtures) || !codeSource(mapType).equals(fixtures)
                || !codeSource(itemType).equals(fixtures)) {
            throw new AssertionError("flow/order-map/item doubles did not load from the fixture directory");
        }
        publish = owner.getMethod("publishResult", taskType, List.class);
        entryName = entryType.getMethod("getName");
        entryLoading = entryType.getMethod("getLoading");
        entryItems = entryType.getMethod("getItems");
        trendingLoading = trendingType.getMethod("getLoading");
        trendingError = trendingType.getMethod("getError");
        trendingGroups = trendingType.getMethod("getGroups");
    }

    private static void cases() throws Exception {
        reset(state(new Spec()), new LinkedHashMap<Object, Object>(), 0);
        step("single-source#1", "s1", "源一", items("s1", "a", "b"));

        reset(state(new Spec()), new LinkedHashMap<Object, Object>(), 0);
        step("two-source-order#1", "s1", "源一", items("s1", "a"));
        step("two-source-order#2", "s2", "源二", items("s2", "b"));

        reset(state(new Spec()), new LinkedHashMap<Object, Object>(), 0);
        step("empty-items-no-tab#1", "s3", "源三", items("s3"));

        reset(state(new Spec()), new LinkedHashMap<Object, Object>(), 0);
        step("duplicate-key-single-tab#1", "s1", "源一", items("s1", "a"));
        step("duplicate-key-single-tab#2", "s1", "源一", items("s1", "b"));

        Spec loaded = new Spec();
        loaded.results.put("s0", entry("s0", "源零", items("s0")));
        reset(state(loaded), new LinkedHashMap<Object, Object>(), 0);
        step("tabs-empty-add#1", "s2", "源二", items("s2", "b"));

        Spec tabbed = new Spec();
        tabbed.tabs.add(pair("s1", "源一"));
        tabbed.tabs.add(pair("s2", "源二"));
        tabbed.results.put("s1", entry("s1", "源一", items("s1", "a")));
        reset(state(tabbed), new LinkedHashMap<Object, Object>(), 0);
        step("tabs-present-no-add#1", "s1", "源一", items("s1", "a2"));

        Spec stale = new Spec();
        stale.tabs.add(pair("s0", "源零"));
        stale.results.put("s0", entry("s0", "源零", items("s0", "x")));
        reset(state(stale), new LinkedHashMap<Object, Object>(), 0);
        step("results-retain-old-source#1", "s1", "源一", items("s1", "a"));

        Spec mixed = new Spec();
        mixed.results.put("s0", entry("s0", "源零", items("s0")));
        mixed.results.put("s5", entry("s5", "源五", items("s5", "y")));
        reset(state(mixed), new LinkedHashMap<Object, Object>(), 0);
        step("aggregated-skips-empty#1", "s2", "源二", items("s2", "b"));

        Spec shuffled = new Spec();
        shuffled.results.put("s3", entry("s3", "源三", items("s3", "c")));
        shuffled.results.put("s1", entry("s1", "源一", items("s1", "a")));
        shuffled.results.put("s2", entry("s2", "源二", items("s2", "b")));
        shuffled.tabs.add(pair("s1", "源一"));
        shuffled.tabs.add(pair("s2", "源二"));
        shuffled.tabs.add(pair("s3", "源三"));
        reset(state(shuffled), order("s1", 0, "s2", 1, "s3", 2), 3);
        step("three-source-shuffled#1", "s4", "源四", items("s4", "d"));

        reset(state(new Spec()), new LinkedHashMap<Object, Object>(), 0);
        Spec concurrent = new Spec();
        concurrent.input = "retry";
        concurrent.keyword = "retry";
        concurrent.searching = false;
        concurrent.selectedTab = 7;
        concurrent.history = new ArrayList<Object>(Arrays.asList("h9"));
        concurrent.results.put("s9", entry("s9", "源九", items("s9", "z")));
        concurrent.tabs.add(pair("s9", "源九"));
        flow.failures = 1;
        flow.interleave = state(concurrent);
        step("cas-retry-once#1", "s1", "源一", items("s1", "a"));

        reset(state(new Spec()), new LinkedHashMap<Object, Object>(), 0);
        Spec racer = new Spec();
        racer.keyword = "race";
        racer.results.put("s8", entry("s8", "源八", items("s8", "w")));
        racer.tabs.add(pair("s8", "源八"));
        flow.pending = state(racer);
        step("cas-identity-mismatch#1", "s1", "源一", items("s1", "a"));

        Spec rich = new Spec();
        rich.input = "iron man";
        rich.keyword = "钢铁";
        rich.searching = false;
        rich.selectedTab = 9;
        rich.history = new ArrayList<Object>(Arrays.asList("h9", "h8", "h7"));
        rich.resultViewMode = 2;
        rich.trendingViewMode = 1;
        rich.trendingCat = 5;
        rich.trendingGroupKey = "k9";
        rich.trendingSwitching = false;
        rich.trendLoading = true;
        rich.trendError = true;
        rich.trendGroups = new ArrayList<Object>(Arrays.asList("g1"));
        rich.suggestions = new ArrayList<Object>(Arrays.asList("x", "y"));
        rich.suggestionsLoading = true;
        rich.showSuggestions = false;
        rich.blocked = new LinkedHashSet<Object>(Arrays.asList("a", "b"));
        rich.onlyDefaultSource = true;
        reset(state(rich), new LinkedHashMap<Object, Object>(), 0);
        step("other-fields-preserved#1", "s2", "源二", items("s2", "a"));

        reset(state(new Spec()), new LinkedHashMap<Object, Object>(), 0);
        step("null-items-throws#1", "s1", "源一", null);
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
        if (!jar.isFile()) {
            throw new IllegalArgumentException("the converted DEX slice jar is missing: " + jar);
        }
        load(jar, fixtures);
        cases();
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
