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

import com.orhanobut.hawk.Hawk;
import core.ui.fixture.FakeStateFlow;
import core.ui.fixture.RecordingScheduler;
import core.ui.fixture.SchedulerBridge;
import core.ui.fixture.ThrowingScheduler;

/**
 * Runs the B7c {@code SearchViewModel} scheduler dispatch against one side JAR.
 *
 * <p>The view model is allocated with {@link Unsafe} (the Kotlin constructor never runs), its
 * {@code _state} gets a {@link FakeStateFlow} and its {@code searchScheduler} a recording or
 * rejecting scheduler double.  A case either only inspects the scheduled call or also runs the
 * captured command, so the retired synthetic runnable and its named replacement both execute
 * their real {@code run()} bytecode.  Android's main handler runs posted commands inline.
 */
public final class SearchSchedulerHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.SearchViewModel";
    private static final String TASK = "com.github.tvbox.osc.mobile.data.SearchViewModel$SearchTask";
    private static final String STATE = "com.github.tvbox.osc.mobile.data.SearchUiState";
    private static Unsafe unsafe;

    private SearchSchedulerHarness() {
    }

    public static void main(String[] args) throws Exception {
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true);
        unsafe = (Unsafe) field.get(null);
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(args[1]).toUri().toURL()},
                SearchSchedulerHarness.class.getClassLoader());
        List<Map<String, String>> rows = new ArrayList<Map<String, String>>();
        for (String[] scenario : SCENARIOS) {
            rows.add(run(side, scenario[0], scenario[1], scenario[2], "run".equals(scenario[3])));
        }
        Files.write(Paths.get(args[0]), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    /** name, method, scheduler kind (none|recording|throwing), "run" when the command runs. */
    private static final String[][] SCENARIOS = {
            {"advance-no-scheduler", "scheduleAdvance", "none", ""},
            {"advance-scheduled", "scheduleAdvance", "recording", ""},
            {"advance-run-pending", "scheduleAdvance", "recording", "run"},
            {"advance-run-idle", "scheduleAdvance", "recording", "run"},
            {"advance-rejected", "scheduleAdvance", "throwing", ""},
            {"timeout-no-scheduler", "scheduleTimeout", "none", ""},
            {"timeout-scheduled", "scheduleTimeout", "recording", ""},
            {"timeout-run", "scheduleTimeout", "recording", "run"},
            {"timeout-rejected", "scheduleTimeout", "throwing", ""},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String method,
            String kind, boolean runCommand) throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        Hawk.reset();
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Object model = unsafe.allocateInstance(modelClass);
        seed(modelClass, model);
        Class<?> stateClass = Class.forName(STATE, true, side);
        set(modelClass, model, "_state", new FakeStateFlow(newState(stateClass, side)));
        set(modelClass, model, "mainHandler$delegate", new LazyValue(new android.os.Handler()));
        Object task = newTask(side, "source-a", "token-1");
        RecordingScheduler recording = null;
        List<String> calls = new ArrayList<String>();
        if ("recording".equals(kind) || "throwing".equals(kind)) {
            java.util.Set<String> pending = new java.util.HashSet<String>();
            if (name.equals("advance-run-pending")) {
                pending.add("source-a");
            }
            set(modelClass, model, "pendingKeys", pending);
            if ("recording".equals(kind)) {
                recording = new RecordingScheduler();
                set(modelClass, model, "searchScheduler", recording);
            } else {
                ThrowingScheduler rejecting = new ThrowingScheduler();
                calls = rejecting.calls;
                set(modelClass, model, "searchScheduler", rejecting);
            }
        }
        String thrown = "";
        try {
            model.getClass().getMethod(method, Class.forName(TASK, true, side)).invoke(model, task);
        } catch (Throwable error) {
            thrown = describe(error);
        }
        if (runCommand && recording != null && recording.last != null) {
            try {
                recording.last.run();
            } catch (Throwable error) {
                thrown = thrown.isEmpty() ? describe(error) : thrown + " | " + describe(error);
            }
        }
        row.put("calls", String.valueOf(recording == null ? calls : recording.calls));
        row.put("released", String.valueOf(field(modelClass, model, "releasedKeys")));
        row.put("events", String.valueOf(SchedulerBridge.EVENTS));
        row.put("thrown", thrown);
        row.put("state", state(modelClass, model));
        return row;
    }

    private static String describe(Throwable error) {
        Throwable cause = error;
        while (cause instanceof java.lang.reflect.InvocationTargetException
                && cause.getCause() != null) {
            cause = cause.getCause();
        }
        return cause.getClass().getName() + ": " + String.valueOf(cause.getMessage());
    }

    private static Object newTask(URLClassLoader side, String sourceKey, String token)
            throws Exception {
        Class<?> taskClass = Class.forName(TASK, true, side);
        Constructor<?> ctor = taskClass.getConstructor(String.class, String.class, String.class,
                String.class);
        return ctor.newInstance(sourceKey, "Source A", token, "query");
    }

    private static Object newState(Class<?> stateClass, URLClassLoader side) throws Exception {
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
        return ctor.newInstance("typed-input", "chosen-keyword", true, tabs, 0, results, empty,
                history, 0, 0, 1, "group-a", false, trending, empty, false, false, blocked, false);
    }

    /** Fills the containers the released bodies touch after the constructor was skipped. */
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

    /** A resolved kotlin.Lazy so {@code getMainHandler()} returns the handler double. */
    private static final class LazyValue implements kotlin.Lazy<Object> {
        private final Object value;

        LazyValue(Object value) {
            this.value = value;
        }

        @Override
        public Object getValue() {
            return value;
        }

        @Override
        public boolean isInitialized() {
            return true;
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
        Field field = modelClass.getDeclaredField("_state");
        field.setAccessible(true);
        FakeStateFlow flow = (FakeStateFlow) field.get(model);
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