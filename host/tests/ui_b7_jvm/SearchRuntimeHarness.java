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

import core.ui.fixture.DispatcherDouble;
import core.ui.fixture.FakeStateFlow;
import core.ui.fixture.JobDouble;
import core.ui.fixture.RecordingScheduler;
import core.ui.fixture.SchedulerBridge;

/**
 * Runs the B7d {@code SearchViewModel} teardown and search-entry members against one side JAR.
 *
 * <p>The view model is allocated with {@link Unsafe} (the Kotlin constructor never runs).  Cases
 * seed the runtime fields (scheduler, executor, dispatcher, running jobs, queued tasks), call one
 * migrated method and record the tracked fields, the scheduler commands, the network side effects,
 * the state and the throwable.  Android's handler and the coroutine scope are doubles.
 */
public final class SearchRuntimeHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.SearchViewModel";
    private static final String TASK = "com.github.tvbox.osc.mobile.data.SearchViewModel$SearchTask";
    private static final String STATE = "com.github.tvbox.osc.mobile.data.SearchUiState";
    private static Unsafe unsafe;

    private SearchRuntimeHarness() {
    }

    public static void main(String[] args) throws Exception {
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true);
        unsafe = (Unsafe) field.get(null);
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(args[1]).toUri().toURL()},
                SearchRuntimeHarness.class.getClassLoader());
        List<Map<String, String>> rows = new ArrayList<Map<String, String>>();
        for (String[] scenario : SCENARIOS) {
            rows.add(run(side, scenario[0], scenario[1]));
        }
        Files.write(Paths.get(args[0]), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    /** case name, case kind; the kind decides both the seeded fields and the invoked method. */
    private static final String[][] SCENARIOS = {
            {"scheduler-null", "stopScheduler"},
            {"scheduler-shutdown", "stopSchedulerRunning"},
            {"runtime-empty", "stopSearchRuntime"},
            {"runtime-jobs", "stopSearchRuntimeBusy"},
            {"cancel-network", "cancelNetwork"},
            {"on-cleared", "onCleared"},
            {"batch-idle", "startBatchIdle"},
            {"batch-busy", "startBatchBusy"},
            {"pause-already", "pauseAlready"},
            {"pause-empty-pending", "pauseEmpty"},
            {"pause-active", "pauseActive"},
            {"search-blank", "searchBlank"},
            {"search-null-input", "searchNullInput"},
            {"search-run", "searchRun"},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String kind)
            throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Object model = unsafe.allocateInstance(modelClass);
        seed(modelClass, model);
        set(modelClass, model, "_state", new FakeStateFlow(newState(stateClass(side), side,
                "searchNullInput".equals(kind) ? "" : "typed-input")));
        RecordingScheduler scheduler = null;
        if (kind.equals("stopSchedulerRunning")) {
            scheduler = new RecordingScheduler();
            set(modelClass, model, "searchScheduler", scheduler);
        } else if (kind.equals("stopSearchRuntimeBusy") || kind.equals("onCleared")) {
            scheduler = new RecordingScheduler();
            set(modelClass, model, "searchScheduler", scheduler);
            Map jobs = new java.util.HashMap();
            jobs.put("source-a", new JobDouble());
            jobs.put("source-b", new JobDouble());
            set(modelClass, model, "runningJobs", jobs);
            if (kind.equals("stopSearchRuntimeBusy")) {
                set(modelClass, model, "searchExecutor", new RecordingScheduler());
                set(modelClass, model, "searchDispatcher", new DispatcherDouble());
            }
        } else if (kind.equals("pauseAlready")) {
            set(modelClass, model, "searchPaused", Boolean.TRUE);
        } else if (kind.equals("pauseActive")) {
            java.util.Set<String> pending = new java.util.HashSet<String>();
            pending.add("source-a");
            set(modelClass, model, "pendingKeys", pending);
        } else if (kind.equals("startBatchIdle")) {
            set(modelClass, model, "currentToken", "token-1");
        } else if (kind.equals("startBatchBusy")) {
            set(modelClass, model, "currentToken", "token-1");
            List queued = new java.util.ArrayList();
            java.util.Set<String> pending = new java.util.HashSet<String>();
            for (int i = 0; i < 8; i++) {
                queued.add(newTask(side, "source-" + i, "token-1"));
                pending.add("source-" + i);
            }
            set(modelClass, model, "waitingTasks", queued);
            set(modelClass, model, "pendingKeys", pending);
        }
        String thrown = "";
        try {
            invoke(model, modelClass, kind, side);
        } catch (Throwable error) {
            thrown = describe(error);
        }
        row.put("calls", scheduler == null ? "[]" : String.valueOf(scheduler.calls));
        row.put("events", String.valueOf(SchedulerBridge.EVENTS));
        row.put("network", String.valueOf(SchedulerBridge.NETWORK));
        row.put("paused", String.valueOf(field(modelClass, model, "searchPaused")));
        row.put("token", String.valueOf(field(modelClass, model, "currentToken")));
        row.put("scheduler", String.valueOf(field(modelClass, model, "searchScheduler") == null
                ? "null" : "set"));
        row.put("executor", String.valueOf(field(modelClass, model, "searchExecutor") == null
                ? "null" : "set"));
        row.put("dispatcher", String.valueOf(field(modelClass, model, "searchDispatcher") == null
                ? "null" : "set"));
        row.put("jobs", String.valueOf(((Map) field(modelClass, model, "runningJobs")).size()));
        row.put("waiting", String.valueOf(((List) field(modelClass, model, "waitingTasks")).size()));
        row.put("started", String.valueOf(((java.util.Set) field(modelClass, model,
                "startedKeys")).size()));
        row.put("state", state(modelClass, model));
        row.put("thrown", thrown);
        return row;
    }

    private static void invoke(Object model, Class<?> modelClass, String kind, URLClassLoader side)
            throws Exception {
        Object task = newTask(side, "source-a", "token-1");
        if (kind.equals("stopScheduler") || kind.equals("stopSchedulerRunning")) {
            model.getClass().getMethod("stopScheduler").invoke(model);
        } else if (kind.equals("stopSearchRuntime") || kind.equals("stopSearchRuntimeBusy")) {
            model.getClass().getMethod("stopSearchRuntime").invoke(model);
        } else if (kind.equals("cancelNetwork")) {
            model.getClass().getMethod("cancelNetwork").invoke(model);
        } else if (kind.equals("onCleared")) {
            model.getClass().getMethod("onCleared").invoke(model);
        } else if (kind.equals("startBatchIdle") || kind.equals("startBatchBusy")) {
            model.getClass().getMethod("startBatch", String.class).invoke(model, "token-1");
        } else if (kind.equals("pauseAlready") || kind.equals("pauseEmpty")
                || kind.equals("pauseActive")) {
            model.getClass().getMethod("pauseSearch").invoke(model);
        } else if (kind.equals("searchBlank")) {
            model.getClass().getMethod("search", String.class, String.class)
                    .invoke(model, "   ", null);
        } else if (kind.equals("searchNullInput")) {
            model.getClass().getMethod("search", String.class, String.class)
                    .invoke(model, null, null);
        } else if (kind.equals("searchRun")) {
            model.getClass().getMethod("search", String.class, String.class)
                    .invoke(model, " kitten ", "group-a");
        } else {
            throw new IllegalArgumentException("unknown case kind " + kind);
        }
    }

    private static String describe(Throwable error) {
        Throwable cause = error;
        while (cause instanceof java.lang.reflect.InvocationTargetException
                && cause.getCause() != null) {
            cause = cause.getCause();
        }
        return cause.getClass().getName() + ": " + String.valueOf(cause.getMessage());
    }

    private static Class<?> stateClass(URLClassLoader side) throws Exception {
        return Class.forName(STATE, true, side);
    }

    private static Object newTask(URLClassLoader side, String sourceKey, String token)
            throws Exception {
        Class<?> taskClass = Class.forName(TASK, true, side);
        Constructor<?> ctor = taskClass.getConstructor(String.class, String.class, String.class,
                String.class);
        // The released constructor order is (sourceKey, sourceName, word, token).
        return ctor.newInstance(sourceKey, "Source " + sourceKey, "query", token);
    }

    private static Object newState(Class<?> stateClass, URLClassLoader side, String input)
            throws Exception {
        Class<?> trendingClass = Class.forName(STATE.replace("SearchUiState", "TrendingState"),
                true, side);
        Object trending = trendingClass.getConstructor(boolean.class, boolean.class, List.class)
                .newInstance(false, false, new ArrayList<String>());
        List<String> tabs = new ArrayList<String>();
        tabs.add("tab-0");
        List<String> history = new ArrayList<String>();
        history.add("history-entry");
        List<String> empty = new ArrayList<String>();
        Map<String, Object> results = new LinkedHashMap<String, Object>();
        java.util.Set<String> blocked = new java.util.HashSet<String>();
        Constructor<?> ctor = stateClass.getConstructor(String.class, String.class, boolean.class,
                List.class, int.class, Map.class, List.class, List.class, int.class, int.class,
                int.class, String.class, boolean.class, trendingClass, List.class, boolean.class,
                boolean.class, java.util.Set.class, boolean.class);
        return ctor.newInstance(input, "chosen-keyword", true, tabs, 0, results, empty, history,
                0, 0, 1, "group-a", false, trending, empty, false, false, blocked, false);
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

    private static Object field(Class<?> modelClass, Object model, String name) throws Exception {
        Field field = modelClass.getDeclaredField(name);
        field.setAccessible(true);
        return field.get(model);
    }

    private static void set(Class<?> modelClass, Object model, String name, Object value)
            throws Exception {
        Field field = modelClass.getDeclaredField(name);
        field.setAccessible(true);
        field.set(model, value);
    }

    private static String state(Class<?> modelClass, Object model) throws Exception {
        FakeStateFlow flow = (FakeStateFlow) field(modelClass, model, "_state");
        Object state = flow == null ? null : flow.value;
        if (state == null) {
            return "null";
        }
        List<String> rows = new ArrayList<String>();
        for (Field member : state.getClass().getDeclaredFields()) {
            if (java.lang.reflect.Modifier.isStatic(member.getModifiers())) {
                continue;
            }
            member.setAccessible(true);
            rows.add(member.getName() + "=" + String.valueOf(member.get(state)));
        }
        java.util.Collections.sort(rows);
        return "{" + String.join(", ", rows) + "}";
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