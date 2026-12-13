import android.os.Build;
import core.ui.fixture.FakeStateFlow;
import core.ui.fixture.JobDouble;
import core.ui.fixture.Json;
import core.ui.fixture.RecordingScheduler;
import core.ui.fixture.SchedulerBridge;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import sun.misc.Unsafe;

/**
 * Drives the released UI SearchViewModel scheduler methods against test doubles.
 *
 * <p>The model class comes from the released UI DEX (reference or candidate); Android, coroutines,
 * OkGo and JsLoader are doubles. No device, ART, dispatcher, network or plugin is executed.
 */
public final class SchedulerHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.SearchViewModel";
    private static final String TASK = OWNER + "$SearchTask";
    private static final String STATE = "com.github.tvbox.osc.mobile.data.SearchUiState";
    private static Unsafe unsafe;

    private SchedulerHarness() {
    }

    public static void main(String[] args) throws Exception {
        String fixturePath = args[0];
        String outputPath = args[1];
        String jarPath = args[2];
        String raw = new String(Files.readAllBytes(Paths.get(fixturePath)), StandardCharsets.UTF_8);
        Map<String, Object> fixture = object(Json.parse(raw));
        Build.VERSION.SDK_INT = number(fixture, "sdkInt").intValue();
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true);
        unsafe = (Unsafe) field.get(null);
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(jarPath).toUri().toURL()},
                SchedulerHarness.class.getClassLoader());
        List<Object> out = new ArrayList<Object>();
        for (Object element : array(fixture, "cases")) {
            out.add(runCase(object(element), side));
        }
        Files.write(Paths.get(outputPath), Json.write(out).getBytes(StandardCharsets.UTF_8));
        side.close();
        // No thread survives the replay; scheduled actions were only recorded.
        System.exit(0);
    }

    private static Map<String, Object> runCase(Map<String, Object> testCase, URLClassLoader side) throws Exception {
        SchedulerBridge.reset();
        Map<String, Object> observation = new LinkedHashMap<String, Object>();
        observation.put("name", string(testCase, "name"));
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Class<?> taskClass = Class.forName(TASK, true, side);
        Class<?> stateClass = Class.forName(STATE, true, side);
        Map<String, Object> tasks = new HashMap<String, Object>();
        for (Object element : array(testCase, "tasks")) {
            Map<String, Object> spec = object(element);
            Constructor<?> constructor = taskClass.getConstructor(String.class, String.class, String.class, String.class);
            constructor.setAccessible(true);
            tasks.put(string(spec, "key"), constructor.newInstance(
                    string(spec, "key"), string(spec, "name"), string(spec, "word"), string(spec, "token")));
        }
        Object model = unsafe.allocateInstance(modelClass);
        set(modelClass, model, "currentToken", string(testCase, "currentToken"));
        Set<Object> pending = Collections.synchronizedSet(new HashSet<Object>());
        pending.addAll(array(testCase, "pending"));
        set(modelClass, model, "pendingKeys", pending);
        List<Object> waiting = Collections.synchronizedList(new ArrayList<Object>());
        for (Object element : array(testCase, "waiting")) {
            waiting.add(tasks.get(String.valueOf(element)));
        }
        set(modelClass, model, "waitingTasks", waiting);
        Set<Object> startedKeys = Collections.synchronizedSet(new HashSet<Object>());
        startedKeys.addAll(array(testCase, "startedKeys"));
        set(modelClass, model, "startedKeys", startedKeys);
        Set<Object> startedTasks = Collections.synchronizedSet(new HashSet<Object>());
        for (Object element : array(testCase, "startedTasks")) {
            startedTasks.add(tasks.get(String.valueOf(element)));
        }
        set(modelClass, model, "startedTasks", startedTasks);
        Map<Object, Object> jobs = Collections.synchronizedMap(new HashMap<Object, Object>());
        for (Object element : array(testCase, "jobs")) {
            jobs.put(String.valueOf(element), new JobDouble());
        }
        set(modelClass, model, "runningJobs", jobs);
        RecordingScheduler scheduler = null;
        if (bool(testCase, "scheduler")) {
            scheduler = new RecordingScheduler();
        }
        set(modelClass, model, "searchScheduler", scheduler);
        Map<String, Object> stateSpec = object(testCase.get("state"));
        Object state = buildState(stateClass);
        set(stateClass, state, "searching", bool(stateSpec, "searching"));
        FakeStateFlow flow = new FakeStateFlow(state);
        flow.failures = number(stateSpec, "failures").intValue();
        set(modelClass, model, "_state", flow);

        List<Object> steps = new ArrayList<Object>();
        try {
            for (Object element : array(testCase, "steps")) {
                steps.add(runStep(object(element), model, taskClass, tasks));
            }
        } catch (Throwable failure) {
            Throwable cause = failure;
            while (cause instanceof java.lang.reflect.InvocationTargetException && cause.getCause() != null) {
                cause = cause.getCause();
            }
            StringBuilder trace = new StringBuilder(cause.getClass().getName() + ": " + cause.getMessage());
            for (StackTraceElement element : cause.getStackTrace()) {
                trace.append(" | ").append(element);
            }
            observation.put("exception", trace.toString());
        }
        observation.put("steps", steps);
        Map<String, Object> last = new LinkedHashMap<String, Object>();
        last.put("pending", sorted(pending));
        List<Object> waitingKeys = new ArrayList<Object>();
        for (Object task : waiting) {
            waitingKeys.add(invoke(task, "getSourceKey", new Class<?>[0]));
        }
        last.put("waiting", waitingKeys);
        last.put("startedKeys", sorted(startedKeys));
        List<Object> started = new ArrayList<Object>();
        for (Object task : startedTasks) {
            started.add(invoke(task, "getSourceKey", new Class<?>[0]));
        }
        Collections.sort(started, new java.util.Comparator<Object>() {
            @Override
            public int compare(Object left, Object right) {
                return String.valueOf(left).compareTo(String.valueOf(right));
            }
        });
        last.put("startedTasks", new ArrayList<Object>(started));
        last.put("jobs", sorted(jobs.keySet()));
        last.put("searching", field(stateClass, flow.getValue(), "searching"));
        last.put("casAttempts", Integer.valueOf(flow.attempts));
        last.put("scheduler", new ArrayList<Object>(scheduler == null ? new ArrayList<String>() : scheduler.calls));
        last.put("network", new ArrayList<Object>(SchedulerBridge.NETWORK));
        observation.put("final", last);
        if (scheduler != null) {
            scheduler.shutdownNow();
        }
        return observation;
    }

    private static Object buildState(Class<?> stateClass) throws Exception {
        Class<?> trendingClass = Class.forName("com.github.tvbox.osc.mobile.data.TrendingState", true,
                stateClass.getClassLoader());
        Object trending = trendingClass.getConstructor(boolean.class, boolean.class, java.util.List.class)
                .newInstance(Boolean.FALSE, Boolean.FALSE, new java.util.ArrayList<Object>());
        for (Constructor<?> constructor : stateClass.getConstructors()) {
            if (constructor.getParameterCount() != 19) {
                continue;
            }
            return constructor.newInstance("", "", Boolean.FALSE, new java.util.ArrayList<Object>(),
                    Integer.valueOf(0), new java.util.LinkedHashMap<Object, Object>(),
                    new java.util.ArrayList<Object>(), new java.util.ArrayList<Object>(),
                    Integer.valueOf(0), Integer.valueOf(0), Integer.valueOf(0), "", Boolean.FALSE,
                    trending, new java.util.ArrayList<Object>(), Boolean.FALSE, Boolean.FALSE,
                    new java.util.LinkedHashSet<Object>(), Boolean.FALSE);
        }
        throw new IllegalStateException("no 19-arg SearchUiState constructor");
    }

    private static Map<String, Object> runStep(Map<String, Object> step, Object model, Class<?> taskClass,
            Map<String, Object> tasks) throws Exception {
        Map<String, Object> row = new LinkedHashMap<String, Object>();
        String op = string(step, "op");
        row.put("op", op);
        if ("submit".equals(op)) {
            Object task = tasks.get(string(step, "task"));
            row.put("return", invoke(model, "submitTask", new Class<?>[]{taskClass}, task));
        } else if ("takeNext".equals(op)) {
            Object task = invoke(model, "takeNextTask", new Class<?>[]{String.class}, string(step, "token"));
            row.put("task", task == null ? null : invoke(task, "getSourceKey", new Class<?>[0]));
        } else if ("startNext".equals(op)) {
            row.put("return", invoke(model, "startNextTask", new Class<?>[]{String.class}, string(step, "token")));
        } else if ("markFinished".equals(op)) {
            row.put("return", invoke(model, "markFinished", new Class<?>[]{String.class, String.class},
                    string(step, "key"), string(step, "token")));
        } else if ("finishIfDone".equals(op)) {
            invoke(model, "finishIfDone", new Class<?>[]{String.class}, string(step, "token"));
        } else {
            throw new IllegalArgumentException("unknown op: " + op);
        }
        return row;
    }

    private static Object invoke(Object instance, String name, Class<?>[] types, Object... args) throws Exception {
        Method method = instance.getClass().getMethod(name, types);
        method.setAccessible(true);
        return method.invoke(instance, args);
    }

    private static void set(Class<?> owner, Object instance, String name, Object value) throws Exception {
        Field field = owner.getDeclaredField(name);
        field.setAccessible(true);
        field.set(instance, value);
    }

    private static Object field(Class<?> owner, Object instance, String name) throws Exception {
        Field field = owner.getDeclaredField(name);
        field.setAccessible(true);
        return field.get(instance);
    }

    private static List<Object> sorted(java.util.Collection<?> values) {
        List<Object> list = new ArrayList<Object>();
        for (Object value : values) {
            list.add(String.valueOf(value));
        }
        Collections.sort(list, new java.util.Comparator<Object>() {
            @Override
            public int compare(Object left, Object right) {
                return String.valueOf(left).compareTo(String.valueOf(right));
            }
        });
        return list;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> object(Object value) {
        return (Map<String, Object>) value;
    }

    @SuppressWarnings("unchecked")
    private static List<Object> array(Map<String, Object> map, String key) {
        Object value = map.get(key);
        return value == null ? new ArrayList<Object>() : (List<Object>) value;
    }

    private static Object get(Map<String, Object> map, String key) {
        return map.get(key);
    }

    private static String string(Map<String, Object> map, String key) {
        Object value = get(map, key);
        return value == null ? "" : String.valueOf(value);
    }

    private static boolean bool(Map<String, Object> map, String key) {
        Object value = get(map, key);
        return value instanceof Boolean && ((Boolean) value).booleanValue();
    }

    private static Number number(Map<String, Object> map, String key) {
        Object value = get(map, key);
        return value instanceof Number ? (Number) value : Long.valueOf(0L);
    }
}
