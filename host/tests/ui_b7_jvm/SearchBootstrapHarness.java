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

import com.orhanobut.hawk.Hawk;
import core.ui.fixture.FakeStateFlow;
import core.ui.fixture.JobDouble;
import core.ui.fixture.SchedulerBridge;

/**
 * Runs the B8 {@code SearchViewModel} constructor and class initializer against one side JAR.
 *
 * <p>Unlike the other search harnesses this one constructs the object for real (no {@link
 * sun.misc.Unsafe}): the released constructor is what is under test, so it runs and the resulting
 * field graph is compared — the initial state, the synchronised queue views, the lazy main-handler
 * delegate and the trending refresh it kicks off.  The flow factory, the read-only view factory,
 * the lazy factory and the coroutine builder are doubles; {@code Hawk} keeps an in-memory store.
 */
public final class SearchBootstrapHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.SearchViewModel";
    private static final String STATE = "com.github.tvbox.osc.mobile.data.SearchUiState";

    private SearchBootstrapHarness() {
    }

    public static void main(String[] args) throws Exception {
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(args[1]).toUri().toURL()},
                SearchBootstrapHarness.class.getClassLoader());
        List<Map<String, String>> rows = new ArrayList<Map<String, String>>();
        for (String[] scenario : SCENARIOS) {
            rows.add(run(side, scenario[0], scenario[1]));
        }
        Files.write(Paths.get(args[0]), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    /** case name, case kind. */
    private static final String[][] SCENARIOS = {
            {"bootstrap-fresh", "fresh"},
            {"bootstrap-seeded", "seeded"},
            {"bootstrap-handler", "handler"},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String kind)
            throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        Hawk.reset();
        if (kind.equals("seeded")) {
            Hawk.put("mobile_search_view_mode", Integer.valueOf(2));
            Hawk.put("mobile_trending_view_mode", Integer.valueOf(3));
            Hawk.put("search_history", new ArrayList<String>(java.util.Arrays.asList("h1", "h2")));
            Hawk.put("mobile_search_blocked_sources",
                    new ArrayList<String>(java.util.Arrays.asList("s1")));
            Hawk.put("mobile_search_only_default", Boolean.TRUE);
        }
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Object model = modelClass.getConstructor().newInstance();
        String handler = "not-requested";
        List<String> handlerEvents = new ArrayList<String>();
        if (kind.equals("handler")) {
            Object delegate = field(modelClass, model, "mainHandler$delegate");
            handlerEvents.add("delegate=" + delegate.getClass().getName());
            Field initialized = delegate.getClass().getMethod("isInitialized").getDeclaringClass()
                    .getDeclaredField("done");
            initialized.setAccessible(true);
            handlerEvents.add("before=" + initialized.getBoolean(delegate));
            Object resolved = modelClass.getMethod("getMainHandler").invoke(model);
            handler = resolved.getClass().getName();
            handlerEvents.add("after=" + initialized.getBoolean(delegate));
            handlerEvents.add("same=" + (resolved == modelClass.getMethod("getMainHandler")
                    .invoke(model)));
        }
        row.put("statics", statics(modelClass));
        row.put("state", stateOf(modelClass, model));
        row.put("collections", collectionsOf(modelClass, model));
        row.put("trendingJob", jobOf(field(modelClass, model, "trendingJob")));
        row.put("block", describe(SchedulerBridge.lastBlock, model));
        row.put("handler", handler + handlerEvents);
        row.put("events", String.valueOf(SchedulerBridge.EVENTS));
        row.put("network", String.valueOf(SchedulerBridge.NETWORK));
        row.put("result", "constructed");
        row.put("thrown", "");
        return row;
    }

    private static String statics(Class<?> modelClass) throws Exception {
        List<String> rows = new ArrayList<String>();
        for (String name : new String[]{"SEARCH_MAX_THREADS", "$stable", "Companion"}) {
            Field field = modelClass.getDeclaredField(name);
            field.setAccessible(true);
            Object value = field.get(null);
            rows.add(name + "=" + (value == null ? "null" : value.getClass().getName()
                    + ":" + String.valueOf(value)));
        }
        return String.valueOf(rows);
    }

    private static String collectionsOf(Class<?> modelClass, Object model) throws Exception {
        List<String> rows = new ArrayList<String>();
        for (String name : new String[]{"_state", "state", "resultOrder", "orderCounter",
                "trendingCache", "pendingKeys", "waitingTasks", "startedKeys", "releasedKeys",
                "runningJobs", "startedTasks", "searchTokenSeq", "mainHandler$delegate",
                "currentToken", "searchExecutor", "searchScheduler", "searchDispatcher",
                "suggestJob"}) {
            Field field = modelClass.getDeclaredField(name);
            field.setAccessible(true);
            Object value = field.get(model);
            if (value instanceof CharSequence) {
                // The token is a plain string and carries no class information, so print it.
                rows.add(name + "=\"" + value + "\"");
            } else {
                rows.add(name + "=" + (value == null ? "null" : value.getClass().getName()));
            }
        }
        return String.valueOf(rows);
    }

    private static String jobOf(Object value) {
        if (value == null) {
            return "null";
        }
        if (!(value instanceof JobDouble)) {
            return value.getClass().getName();
        }
        JobDouble job = (JobDouble) value;
        return value.getClass().getName() + "/cancelled=" + job.cancelled;
    }

    private static String describe(Object value, Object model) throws Exception {
        if (value == null) {
            return "null";
        }
        List<String> rows = new ArrayList<String>();
        for (Field field : value.getClass().getDeclaredFields()) {
            if (java.lang.reflect.Modifier.isStatic(field.getModifiers())) {
                continue;
            }
            field.setAccessible(true);
            Object captured;
            try {
                captured = field.get(value);
            } catch (IllegalAccessException error) {
                captured = "unreadable";
            }
            if (captured == model) {
                rows.add(field.getName() + "=model");
            } else if (captured instanceof java.util.Collection) {
                rows.add(field.getName() + "=size:" + ((java.util.Collection<?>) captured).size());
            } else {
                rows.add(field.getName() + "=" + String.valueOf(captured));
            }
        }
        java.util.Collections.sort(rows);
        return value.getClass().getName() + "{" + String.join(", ", rows) + "}";
    }

    private static Object field(Class<?> modelClass, Object model, String name) throws Exception {
        Field field = modelClass.getDeclaredField(name);
        field.setAccessible(true);
        return field.get(model);
    }

    private static String stateOf(Class<?> modelClass, Object model) throws Exception {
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
