import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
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

import core.ui.fixture.FakeStateFlow;
import core.ui.fixture.JobDouble;
import core.ui.fixture.SchedulerBridge;

/**
 * Runs the B7b {@code SearchViewModel} write-back members against one side JAR.
 *
 * <p>The view model is allocated with {@link Unsafe} so the Kotlin constructor never runs; the
 * {@code _state} field receives a {@link FakeStateFlow} that can fail a fixed number of
 * compare-and-set calls, and {@code suggestJob} an optional job double. Each case records the
 * retry count, every state field afterwards, the scheduler events the follow-up calls emit and
 * the throwable a case ends with, so both sides compare as plain JSON.
 */
public final class SearchStateWriteHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.SearchViewModel";
    private static final String STATE = "com.github.tvbox.osc.mobile.data.SearchUiState";
    private static Unsafe unsafe;

    private SearchStateWriteHarness() {
    }

    public static void main(String[] args) throws Exception {
        String outputPath = args[0];
        String jarPath = args[1];
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true);
        unsafe = (Unsafe) field.get(null);
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(jarPath).toUri().toURL()},
                SearchStateWriteHarness.class.getClassLoader());
        List<Map<String, String>> rows = new ArrayList<Map<String, String>>();
        for (String[] scenario : SCENARIOS) {
            rows.add(run(side, scenario[0], scenario[1], scenario[2],
                    Integer.parseInt(scenario[3]), scenario[4]));
        }
        Files.write(Paths.get(outputPath), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    /** name, method, call argument, injected CAS failures, "job" when suggestJob is set. */
    private static final String[][] SCENARIOS = {
            {"hide-shown", "hideSuggestions", "", "0", ""},
            {"hide-hidden", "hideSuggestions", "", "0", ""},
            {"hide-retry", "hideSuggestions", "", "2", ""},
            {"clear-with-job", "clearInput", "", "0", "job"},
            {"clear-no-job", "clearInput", "", "0", ""},
            {"clear-retry", "clearInput", "", "2", ""},
            {"suggestion-selected", "onSuggestionSelected", "kitten", "0", ""},
            {"tab-valid", "selectTab", "1", "0", ""},
            {"tab-zero", "selectTab", "0", "0", ""},
            {"tab-negative", "selectTab", "-1", "0", ""},
            {"tab-too-big", "selectTab", "3", "0", ""},
            {"tab-retry", "selectTab", "2", "2", ""},
            {"group-different", "selectTrendingGroup", "group-b", "0", ""},
            {"group-current", "selectTrendingGroup", "group-a", "0", ""},
            {"group-retry", "selectTrendingGroup", "group-b", "2", ""},
            {"cat-different", "selectTrendingCat", "3", "0", ""},
            {"cat-current", "selectTrendingCat", "1", "0", ""},
            {"cat-retry", "selectTrendingCat", "3", "2", ""},
            {"cycle-zero", "cycleTrendingViewMode", "", "0", ""},
            {"cycle-three", "cycleTrendingViewMode", "", "0", ""},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String method,
            String argument, int failures, String job) throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Object model = unsafe.allocateInstance(modelClass);
        seed(modelClass, model);
        Class<?> stateClass = Class.forName(STATE, true, side);
        Object state = newState(stateClass, side, name);
        FakeStateFlow flow = new FakeStateFlow(state);
        flow.failures = failures;
        set(modelClass, model, "_state", flow);
        if ("job".equals(job)) {
            set(modelClass, model, "suggestJob", new JobDouble());
        }
        String thrown = "";
        try {
            invoke(model, method, argument);
        } catch (Throwable error) {
            Throwable cause = error;
            while (cause instanceof java.lang.reflect.InvocationTargetException
                    && cause.getCause() != null) {
                cause = cause.getCause();
            }
            thrown = cause.getClass().getName() + ": " + String.valueOf(cause.getMessage());
        }
        row.put("attempts", String.valueOf(flow.attempts));
        row.put("state", describe(flow.value));
        row.put("events", String.valueOf(SchedulerBridge.EVENTS));
        row.put("thrown", thrown);
        return row;
    }

    /** A state with every field distinct, so a wrong mask shows up as a changed field. */
    private static Object newState(Class<?> stateClass, URLClassLoader side, String name)
            throws Exception {
        Class<?> trendingClass = Class.forName(STATE.replace("SearchUiState", "TrendingState"),
                true, side);
        Object trending = trendingClass.getConstructor(boolean.class, boolean.class, List.class)
                .newInstance(false, false, new ArrayList<String>());
        List<String> tabs = new ArrayList<String>();
        tabs.add("tab-0");
        tabs.add("tab-1");
        tabs.add("tab-2");
        List<String> history = new ArrayList<String>();
        history.add("history-entry");
        List<String> suggestions = new ArrayList<String>();
        suggestions.add("suggestion-entry");
        List<String> aggregated = new ArrayList<String>();
        aggregated.add("aggregated-entry");
        Map<String, Object> results = new LinkedHashMap<String, Object>();
        java.util.Set<String> blocked = new java.util.HashSet<String>();
        blocked.add("blocked-key");
        Constructor<?> ctor = stateClass.getConstructor(String.class, String.class, boolean.class,
                List.class, int.class, Map.class, List.class, List.class, int.class, int.class,
                int.class, String.class, boolean.class, trendingClass, List.class, boolean.class,
                boolean.class, java.util.Set.class, boolean.class);
        boolean shown = !name.equals("hide-hidden");
        Object state = ctor.newInstance("typed-input", "chosen-keyword", true, tabs, 2, results,
                aggregated, history, 7, 3, 1, "group-a", true, trending, suggestions, true, shown,
                blocked, false);
        if (name.equals("cycle-zero")) {
            state = ctor.newInstance("typed-input", "chosen-keyword", true, tabs, 2, results,
                    aggregated, history, 7, 0, 1, "group-a", true, trending, suggestions, true, shown,
                    blocked, false);
        }
        return state;
    }

    private static void invoke(Object model, String method, String argument) throws Exception {
        if (method.equals("hideSuggestions") || method.equals("clearInput")
                || method.equals("cycleTrendingViewMode")) {
            model.getClass().getMethod(method).invoke(model);
            return;
        }
        if (method.equals("onSuggestionSelected") || method.equals("selectTrendingGroup")) {
            model.getClass().getMethod(method, String.class).invoke(model, argument);
            return;
        }
        model.getClass().getMethod(method, int.class).invoke(model, Integer.parseInt(argument));
    }

    /**
     * Fills the containers a body may touch: {@link Unsafe#allocateInstance} leaves every field
     * null, while the Kotlin constructor would have initialised the collection fields.
     */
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

    /** Every instance field of the produced state, sorted by name. */
    private static String describe(Object state) throws Exception {
        if (state == null) {
            return "null";
        }
        StringBuilder text = new StringBuilder("{");
        List<String> rows = new ArrayList<String>();
        for (Field field : state.getClass().getDeclaredFields()) {
            if (java.lang.reflect.Modifier.isStatic(field.getModifiers())) {
                continue;
            }
            field.setAccessible(true);
            Object value = field.get(state);
            rows.add(field.getName() + "=" + String.valueOf(value));
        }
        java.util.Collections.sort(rows);
        for (int i = 0; i < rows.size(); i++) {
            if (i > 0) {
                text.append(", ");
            }
            text.append(rows.get(i));
        }
        return text.append('}').toString();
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