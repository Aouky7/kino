import java.io.File;
import java.io.PrintWriter;
import java.lang.reflect.Constructor;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.security.CodeSource;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Runs the twenty-six rebuilt {@code SearchUiState} members from the exact reference or candidate
 * DEX slice.
 *
 * <p>{@code SearchUiState}, {@code TrendingState} and {@code SourceSearchEntry} are the dissected
 * DEX classes; the Kotlin standard library comes from the pinned jar. Every observation is a
 * string, boolean, integer or null so the two replays compare as plain JSON. Composite checks are
 * encoded as pipe-separated strings in a fixed field order.
 */
public final class StateHarness {

    private static final String STATE = "com.github.tvbox.osc.mobile.data.SearchUiState";
    private static final String TRENDING = "com.github.tvbox.osc.mobile.data.TrendingState";
    private static final String ENTRY = "com.github.tvbox.osc.mobile.data.SourceSearchEntry";

    private static final List<Map<String, Object>> STEPS = new ArrayList<Map<String, Object>>();

    private static Class<?> state;
    private static Constructor<?> stateConstructor;
    private static Class<?>[] stateTypes;
    private static Object base;
    private static Object emptyTrending;
    private static Object keyed;
    private static Object keyedEntry;
    private static List<Object> tabsFixture;
    private static Map<Object, Object> resultsFixture;
    private static List<Object> aggregatedFixture;
    private static List<Object> historyFixture;
    private static List<Object> suggestionsFixture;
    private static Set<Object> blockedFixture;

    private StateHarness() {
    }

    /** One observation: the raw value, the pipe-encoded composite, or a thrown exception name. */
    private interface Probe {
        Object run() throws Exception;
    }

    private static String render(Object value) {
        if (value == null) {
            return "null";
        }
        if (value instanceof Boolean || value instanceof Number) {
            return String.valueOf(value);
        }
        StringBuilder out = new StringBuilder("\"");
        for (char character : String.valueOf(value).toCharArray()) {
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

    private static File codeSource(Class<?> type) throws Exception {
        CodeSource source = type.getProtectionDomain().getCodeSource();
        if (source == null || source.getLocation() == null) {
            throw new AssertionError(type.getName() + " has no CodeSource");
        }
        return new File(source.getLocation().toURI()).getCanonicalFile();
    }

    private static Object invoke(Object target, String method, Class<?>[] types, Object... args)
            throws Exception {
        Method found;
        try {
            found = state.getMethod(method, types);
        } catch (NoSuchMethodException error) {
            throw new AssertionError("missing member: " + method, error);
        }
        return found.invoke(target, args);
    }

    private static Object read(Object target, String getter) throws Exception {
        return invoke(target, getter, new Class<?>[0]);
    }

    private static void record(String name, Probe probe) {
        Object returned = null;
        String thrown = null;
        try {
            returned = probe.run();
        } catch (InvocationTargetException error) {
            returned = null;
            thrown = error.getCause() == null ? null : error.getCause().getClass().getName();
        } catch (Exception error) {
            throw new IllegalStateException(name + ": " + error, error);
        }
        if (returned != null && !(returned instanceof String) && !(returned instanceof Number)
                && !(returned instanceof Boolean)) {
            returned = String.valueOf(returned);
        }
        Map<String, Object> observe = new LinkedHashMap<String, Object>();
        observe.put("name", name);
        observe.put("returned", returned);
        observe.put("thrown", thrown);
        STEPS.add(observe);
    }

    private static Object build(String input, String keyword, boolean searching, List<Object> tabs,
                                int selectedTab, Map<Object, Object> results, List<Object> aggregated,
                                List<Object> history, int resultViewMode, int trendingViewMode,
                                int trendingCat, String groupKey, boolean trendingSwitching,
                                Object trendingState, List<Object> suggestions,
                                boolean suggestionsLoading, boolean showSuggestions,
                                Set<Object> blockedSources, boolean onlyDefaultSource) throws Exception {
        return stateConstructor.newInstance(input, keyword, Boolean.valueOf(searching), tabs,
                Integer.valueOf(selectedTab), results, aggregated, history,
                Integer.valueOf(resultViewMode), Integer.valueOf(trendingViewMode),
                Integer.valueOf(trendingCat), groupKey, Boolean.valueOf(trendingSwitching),
                trendingState, suggestions, Boolean.valueOf(suggestionsLoading),
                Boolean.valueOf(showSuggestions), blockedSources, Boolean.valueOf(onlyDefaultSource));
    }

    private static final String[] GETTERS = {"getInput", "getKeyword", "getSearching", "getTabs",
            "getSelectedTab", "getResults", "getAggregated", "getHistory", "getResultViewMode",
            "getTrendingViewMode", "getTrendingCat", "getTrendingGroupKey", "getTrendingSwitching",
            "getTrending", "getSuggestions", "getSuggestionsLoading", "getShowSuggestions",
            "getBlockedSources", "getOnlyDefaultSource"};

    /** Rebuilds the fixture constructor call with one reference argument replaced by null. */
    private static Object constructWithNull(int slot) throws Exception {
        Object[] values = new Object[GETTERS.length];
        for (int index = 0; index < GETTERS.length; index++) {
            values[index] = read(base, GETTERS[index]);
        }
        values[slot] = null;
        return stateConstructor.newInstance(values);
    }

    /** Copies every field of {@code from} back through {@code copy}, overriding input and keyword. */
    private static Object copy(Object from, String input, String keyword) throws Exception {
        String[] getters = {"getInput", "getKeyword", "getSearching", "getTabs", "getSelectedTab",
                "getResults", "getAggregated", "getHistory", "getResultViewMode",
                "getTrendingViewMode", "getTrendingCat", "getTrendingGroupKey",
                "getTrendingSwitching", "getTrending", "getSuggestions", "getSuggestionsLoading",
                "getShowSuggestions", "getBlockedSources", "getOnlyDefaultSource"};
        Object[] values = new Object[getters.length];
        for (int index = 0; index < getters.length; index++) {
            values[index] = read(from, getters[index]);
        }
        values[0] = input;
        values[1] = keyword;
        return invoke(from, "copy", stateTypes, values);
    }

    private static final Object[] REPLACEMENTS = new Object[19];

    /** Every constructor argument of the fixture state, read back through its getters. */
    private static Object[] fieldValues() throws Exception {
        Object[] values = new Object[GETTERS.length];
        for (int index = 0; index < GETTERS.length; index++) {
            values[index] = read(base, GETTERS[index]);
        }
        return values;
    }

    /** A state identical to the fixture except for one slot, which carries a distinct value. */
    private static Object variant(int slot) throws Exception {
        Object[] values = fieldValues();
        values[slot] = REPLACEMENTS[slot];
        return stateConstructor.newInstance(values);
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 3) {
            throw new IllegalArgumentException("owner.jar kotlin.jar out.json");
        }
        File jar = new File(args[0]).getCanonicalFile();
        File kotlinJar = new File(args[1]).getCanonicalFile();
        File out = new File(args[2]);
        ClassLoader loader = StateHarness.class.getClassLoader();
        state = Class.forName(STATE, true, loader);
        Class<?> trending = Class.forName(TRENDING, true, loader);
        Class<?> entry = Class.forName(ENTRY, true, loader);
        for (Class<?> type : new Class<?>[] {state, trending, entry}) {
            File source = codeSource(type);
            if (!source.equals(jar) && !source.equals(kotlinJar)) {
                throw new AssertionError(type.getName() + " came from " + source + ", not the slice jar");
            }
        }
        stateTypes = new Class<?>[] {String.class, String.class, boolean.class, List.class,
                int.class, Map.class, List.class, List.class, int.class, int.class, int.class,
                String.class, boolean.class, trending, List.class, boolean.class, boolean.class,
                Set.class, boolean.class};
        stateConstructor = state.getConstructor(stateTypes);
        emptyTrending = trending.getConstructor(boolean.class, boolean.class, List.class)
                .newInstance(Boolean.FALSE, Boolean.FALSE, new ArrayList<Object>());
        tabsFixture = new ArrayList<Object>(
                Arrays.asList(new kotlin.Pair<String, String>("t", "v")));
        resultsFixture = new LinkedHashMap<Object, Object>();
        aggregatedFixture = new ArrayList<Object>();
        historyFixture = new ArrayList<Object>(Arrays.asList("h1", "h2"));
        suggestionsFixture = new ArrayList<Object>(Arrays.asList("s"));
        blockedFixture = new LinkedHashSet<Object>(Arrays.asList("b1"));
        base = build("输入 kw", "kw", true, tabsFixture, 3, resultsFixture, aggregatedFixture,
                historyFixture, 1, 2, 4, "g", true, emptyTrending, suggestionsFixture, true, true,
                blockedFixture, true);
        keyedEntry = entry.getConstructor(String.class, String.class, boolean.class, List.class)
                .newInstance("s1", "来源", Boolean.FALSE, new ArrayList<Object>());
        Map<Object, Object> results = new LinkedHashMap<Object, Object>();
        results.put("s1", keyedEntry);
        keyed = build("输入 kw", "kw", true, tabsFixture, 3, results, aggregatedFixture,
                historyFixture, 1, 2, 4, "g", true, emptyTrending, suggestionsFixture, true, true,
                blockedFixture, true);

        List<Object> otherTabs = new ArrayList<Object>(
                Arrays.asList(new kotlin.Pair<String, String>("t2", "v2")));
        Map<Object, Object> otherResults = new LinkedHashMap<Object, Object>();
        otherResults.put("s1", keyedEntry);
        REPLACEMENTS[0] = "\u8f93\u5165 kw2";
        REPLACEMENTS[1] = "kw2";
        REPLACEMENTS[2] = Boolean.FALSE;
        REPLACEMENTS[3] = otherTabs;
        REPLACEMENTS[4] = Integer.valueOf(7);
        REPLACEMENTS[5] = otherResults;
        REPLACEMENTS[6] = new ArrayList<Object>(Arrays.asList("a1"));
        REPLACEMENTS[7] = new ArrayList<Object>(Arrays.asList("h9"));
        REPLACEMENTS[8] = Integer.valueOf(0);
        REPLACEMENTS[9] = Integer.valueOf(3);
        REPLACEMENTS[10] = Integer.valueOf(9);
        REPLACEMENTS[11] = "g2";
        REPLACEMENTS[12] = Boolean.FALSE;
        REPLACEMENTS[13] = trending.getConstructor(boolean.class, boolean.class, List.class)
                .newInstance(Boolean.TRUE, Boolean.FALSE, new ArrayList<Object>());
        REPLACEMENTS[14] = new ArrayList<Object>(Arrays.asList("s9"));
        REPLACEMENTS[15] = Boolean.FALSE;
        REPLACEMENTS[16] = Boolean.FALSE;
        REPLACEMENTS[17] = new LinkedHashSet<Object>(Arrays.asList("b9"));
        REPLACEMENTS[18] = Boolean.FALSE;

        for (String getter : new String[] {"getInput", "getKeyword", "getSearching", "getTabs",
                "getSelectedTab", "getResults", "getAggregated", "getHistory", "getResultViewMode",
                "getTrendingViewMode", "getTrendingCat", "getTrendingGroupKey",
                "getTrendingSwitching", "getTrending", "getSuggestions", "getSuggestionsLoading",
                "getShowSuggestions", "getBlockedSources", "getOnlyDefaultSource"}) {
            final String name = getter.substring(3).replaceAll("([a-z0-9])([A-Z])", "$1-$2")
                    .toLowerCase();
            record("getter-" + name, new Probe() {
                public Object run() throws Exception {
                    return read(base, getter);
                }
            });
        }
        record("getter-identity", new Probe() {
            public Object run() throws Exception {
                return (read(base, "getTabs") == tabsFixture) + "|"
                        + (read(base, "getResults") == resultsFixture) + "|"
                        + (read(base, "getAggregated") == aggregatedFixture) + "|"
                        + (read(base, "getHistory") == historyFixture) + "|"
                        + (read(base, "getTrending") == emptyTrending) + "|"
                        + (read(base, "getSuggestions") == suggestionsFixture) + "|"
                        + (read(base, "getBlockedSources") == blockedFixture);
            }
        });
        record("has-keyword-non-empty", new Probe() {
            public Object run() throws Exception {
                return read(base, "getHasKeyword");
            }
        });
        record("has-keyword-empty", new Probe() {
            public Object run() throws Exception {
                return read(copy(base, "输入 kw", ""), "getHasKeyword");
            }
        });
        record("has-keyword-blank", new Probe() {
            public Object run() throws Exception {
                return read(copy(base, "\u8f93\u5165 kw", " "), "getHasKeyword");
            }
        });
        record("entry-of-hit", new Probe() {
            public Object run() throws Exception {
                return Boolean.valueOf(invoke(keyed, "entryOf", new Class<?>[] {String.class}, "s1")
                        == keyedEntry);
            }
        });
        record("entry-of-miss", new Probe() {
            public Object run() throws Exception {
                return invoke(keyed, "entryOf", new Class<?>[] {String.class}, "s2");
            }
        });
        record("entry-of-null-key", new Probe() {
            public Object run() throws Exception {
                return invoke(keyed, "entryOf", new Class<?>[] {String.class}, (Object) null);
            }
        });
        for (int slot : new int[] {0, 1, 3, 5, 6, 7, 11, 13, 14, 17}) {
            final int constructorSlot = slot;
            record("ctor-null-" + GETTERS[slot].substring(3).replaceAll("([a-z0-9])([A-Z])", "$1-$2")
                    .toLowerCase(), new Probe() {
                public Object run() throws Exception {
                    return constructWithNull(constructorSlot);
                }
            });
        }
        record("copy-changed-keyword", new Probe() {
            public Object run() throws Exception {
                Object changed = copy(base, "输入 kw", "kw2");
                return read(changed, "getKeyword") + "|" + (changed != base) + "|"
                        + read(base, "getKeyword");
            }
        });
        record("copy-identical", new Probe() {
            public Object run() throws Exception {
                Object twin = copy(base, "输入 kw", "kw");
                return invoke(base, "equals", new Class<?>[] {Object.class}, twin) + "|"
                        + read(base, "hashCode").equals(read(twin, "hashCode")) + "|"
                        + (twin != base);
            }
        });
        record("equals-field-set", new Probe() {
            public Object run() throws Exception {
                StringBuilder out = new StringBuilder();
                for (int slot = 2; slot < GETTERS.length; slot++) {
                    if (out.length() > 0) {
                        out.append('|');
                    }
                    out.append(invoke(base, "equals", new Class<?>[] {Object.class}, variant(slot)));
                }
                return out.toString();
            }
        });
        record("copy-field-fidelity", new Probe() {
            public Object run() throws Exception {
                Object[] reference = fieldValues();
                StringBuilder out = new StringBuilder();
                for (int slot = 0; slot < GETTERS.length; slot++) {
                    Object[] values = fieldValues();
                    values[slot] = REPLACEMENTS[slot];
                    Object twin = invoke(base, "copy", stateTypes, values);
                    StringBuilder bits = new StringBuilder();
                    for (int index = 0; index < GETTERS.length; index++) {
                        Object left = read(twin, GETTERS[index]);
                        Object right = reference[index];
                        boolean same = left == null ? right == null : left.equals(right);
                        bits.append(same ? '0' : '1');
                    }
                    if (out.length() > 0) {
                        out.append('|');
                    }
                    out.append(bits);
                }
                return out.toString();
            }
        });
        record("copy-null-fields", new Probe() {
            public Object run() throws Exception {
                StringBuilder out = new StringBuilder();
                for (int slot : new int[] {0, 1, 3, 5, 6, 7, 11, 13, 14, 17}) {
                    Object[] values = fieldValues();
                    values[slot] = null;
                    String name;
                    try {
                        invoke(base, "copy", stateTypes, values);
                        name = "none";
                    } catch (InvocationTargetException error) {
                        Throwable cause = error.getCause();
                        name = cause == null ? "none" : cause.getClass().getName();
                    }
                    if (out.length() > 0) {
                        out.append('|');
                    }
                    out.append(name);
                }
                return out.toString();
            }
        });
        record("equals-self", new Probe() {
            public Object run() throws Exception {
                return invoke(base, "equals", new Class<?>[] {Object.class}, base);
            }
        });
        record("equals-same-content", new Probe() {
            public Object run() throws Exception {
                return invoke(base, "equals", new Class<?>[] {Object.class},
                        copy(base, "输入 kw", "kw"));
            }
        });
        record("equals-keyword-differs", new Probe() {
            public Object run() throws Exception {
                return invoke(base, "equals", new Class<?>[] {Object.class},
                        copy(base, "输入 kw", "other"));
            }
        });
        record("equals-input-differs", new Probe() {
            public Object run() throws Exception {
                return invoke(base, "equals", new Class<?>[] {Object.class},
                        copy(base, "输入 other", "kw"));
            }
        });
        record("equals-null-and-foreign", new Probe() {
            public Object run() throws Exception {
                return invoke(base, "equals", new Class<?>[] {Object.class}, (Object) null) + "|"
                        + invoke(base, "equals", new Class<?>[] {Object.class}, "text");
            }
        });
        record("hash-code", new Probe() {
            public Object run() throws Exception {
                return read(base, "hashCode");
            }
        });
        record("hash-code-equal-instances", new Probe() {
            public Object run() throws Exception {
                return read(base, "hashCode").equals(read(copy(base, "输入 kw", "kw"), "hashCode"));
            }
        });
        record("hash-code-keyed", new Probe() {
            public Object run() throws Exception {
                return read(keyed, "hashCode");
            }
        });
        record("to-string", new Probe() {
            public Object run() throws Exception {
                return read(base, "toString");
            }
        });

        StringBuilder json = new StringBuilder("[\n");
        for (int index = 0; index < STEPS.size(); index++) {
            Map<String, Object> observe = STEPS.get(index);
            json.append("  {\"name\":").append(render(observe.get("name")))
                    .append(",\"returned\":").append(render(observe.get("returned")))
                    .append(",\"thrown\":").append(render(observe.get("thrown"))).append('}');
            json.append(index + 1 == STEPS.size() ? "\n" : ",\n");
        }
        File parent = out.getAbsoluteFile().getParentFile();
        if (parent != null) {
            parent.mkdirs();
        }
        PrintWriter writer = new PrintWriter(out, "UTF-8");
        try {
            writer.print(json.append("]\n").toString());
        } finally {
            writer.close();
        }
        System.out.print("PASS steps=" + STEPS.size() + "\n");
    }
}
