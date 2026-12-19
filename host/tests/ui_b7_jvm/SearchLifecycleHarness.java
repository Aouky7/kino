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
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledThreadPoolExecutor;
import java.util.concurrent.SynchronousQueue;
import java.util.concurrent.ThreadFactory;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import sun.misc.Unsafe;

import core.ui.fixture.ContinuationDouble;
import core.ui.fixture.FakeStateFlow;
import core.ui.fixture.Function1Double;
import core.ui.fixture.JobDouble;
import core.ui.fixture.SchedulerBridge;

/**
 * Runs the B7g {@code SearchViewModel} runtime-creation, timer-callback and suspend-entry members
 * against one side JAR.
 *
 * <p>The view model is allocated with {@link Unsafe} (the Kotlin constructor never runs).  The
 * coroutine builders, dispatcher lookup and executor-to-dispatcher conversion are doubles that
 * record their calls; the pool and scheduler the runtime creation builds are real JDK objects,
 * inspected through their public configuration and (with {@code --add-opens}) their thread
 * factory's produced thread name and daemon flag.
 */
public final class SearchLifecycleHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.SearchViewModel";
    private static final String TASK = "com.github.tvbox.osc.mobile.data.SearchViewModel$SearchTask";
    private static final String STATE = "com.github.tvbox.osc.mobile.data.SearchUiState";
    private static Unsafe unsafe;

    private SearchLifecycleHarness() {
    }

    public static void main(String[] args) throws Exception {
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true);
        unsafe = (Unsafe) field.get(null);
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(args[1]).toUri().toURL()},
                SearchLifecycleHarness.class.getClassLoader());
        List<Map<String, String>> rows = new ArrayList<Map<String, String>>();
        for (String[] scenario : SCENARIOS) {
            rows.add(run(side, scenario[0], scenario[1]));
        }
        Files.write(Paths.get(args[0]), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    /** case name, case kind. */
    private static final String[][] SCENARIOS = {
            {"ensure-fresh", "ensure"},
            {"ensure-alive", "ensureAlive"},
            {"ensure-shutdown", "ensureShutdown"},
            {"ensure-executor-alive", "ensureExecutorAlive"},
            {"ensure-scheduler-alive", "ensureSchedulerAlive"},
            {"advance-pending", "advancePending"},
            {"advance-not-pending", "advanceNotPending"},
            {"advance-already-released", "advanceAlreadyReleased"},
            {"advance-start-next", "advanceStartNext"},
            {"timeout-mark-false", "timeoutMarkFalse"},
            {"timeout-finish", "timeoutFinish"},
            {"request-timeout", "request"},
            {"iqiyi-suggest", "iqiyi"},
            {"tencent-suggest", "tencent"},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String kind)
            throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Class<?> taskClass = Class.forName(TASK, true, side);
        Class<?> stateClass = Class.forName(STATE, true, side);
        Object model = unsafe.allocateInstance(modelClass);
        seed(modelClass, model);
        set(modelClass, model, "_state", new FakeStateFlow(newState(stateClass, side)));
        set(modelClass, model, "mainHandler$delegate", new LazyValue(new android.os.Handler()));
        Object task = newTask(side, "source-a", "token-1");

        Object presetExecutor = null;
        Object presetScheduler = null;
        if (kind.equals("ensureAlive") || kind.equals("ensureShutdown")
                || kind.equals("ensureExecutorAlive")) {
            presetExecutor = new ThreadPoolExecutor(0, 2, 30L, TimeUnit.SECONDS,
                    new SynchronousQueue(), new ThreadFactory() {
                        @Override
                        public Thread newThread(Runnable runnable) {
                            Thread thread = new Thread(runnable, "preset-worker");
                            thread.setDaemon(true);
                            return thread;
                        }
                    });
        }
        if (kind.equals("ensureAlive") || kind.equals("ensureShutdown")
                || kind.equals("ensureSchedulerAlive")) {
            presetScheduler = new ScheduledThreadPoolExecutor(1, new ThreadFactory() {
                @Override
                public Thread newThread(Runnable runnable) {
                    Thread thread = new Thread(runnable, "preset-timer");
                    thread.setDaemon(true);
                    return thread;
                }
            });
        }
        if (kind.equals("ensureShutdown")) {
            ((ThreadPoolExecutor) presetExecutor).shutdownNow();
            ((ScheduledExecutorService) presetScheduler).shutdownNow();
        }
        if (presetExecutor != null) {
            set(modelClass, model, "searchExecutor", presetExecutor);
        }
        if (presetScheduler != null) {
            set(modelClass, model, "searchScheduler", presetScheduler);
        }

        java.util.Set<String> pending = new java.util.HashSet<String>();
        java.util.Set<String> released = new java.util.HashSet<String>();
        List waiting = new java.util.ArrayList();
        java.util.Set startedKeys = new java.util.HashSet();
        java.util.Set startedTasks = new java.util.HashSet();
        Map running = new java.util.HashMap();
        if (kind.equals("advancePending") || kind.equals("advanceAlreadyReleased")
                || kind.equals("advanceStartNext") || kind.equals("timeoutFinish")) {
            pending.add("source-a");
        }
        if (kind.equals("advanceAlreadyReleased")) {
            released.add("source-a");
        }
        if (kind.equals("advanceStartNext")) {
            waiting.add(newTask(side, "source-a", "token-1"));
            set(modelClass, model, "currentToken", "token-1");
        }
        if (kind.equals("timeoutFinish")) {
            startedTasks.add(task);
            running.put("source-a", new JobDouble());
            set(modelClass, model, "currentToken", "token-1");
        }
        if (kind.equals("timeoutMarkFalse")) {
            set(modelClass, model, "currentToken", "other-token");
        }
        set(modelClass, model, "pendingKeys", pending);
        set(modelClass, model, "releasedKeys", released);
        set(modelClass, model, "waitingTasks", waiting);
        set(modelClass, model, "startedKeys", startedKeys);
        set(modelClass, model, "startedTasks", startedTasks);
        set(modelClass, model, "runningJobs", running);

        String thrown = "";
        Object result = null;
        try {
            result = invoke(model, modelClass, taskClass, task, kind);
        } catch (Throwable error) {
            thrown = describe(error);
        }
        row.put("executor", executorInfo(field(modelClass, model, "searchExecutor")));
        row.put("executorFactory", factoryInfo(field(modelClass, model, "searchExecutor")));
        row.put("scheduler", schedulerInfo(field(modelClass, model, "searchScheduler")));
        row.put("schedulerFactory", factoryInfo(field(modelClass, model, "searchScheduler")));
        row.put("dispatcher", String.valueOf(field(modelClass, model, "searchDispatcher") == null
                ? "null" : "set"));
        row.put("executorPreserved", String.valueOf(field(modelClass, model, "searchExecutor")
                == presetExecutor && presetExecutor != null));
        row.put("schedulerPreserved", String.valueOf(field(modelClass, model, "searchScheduler")
                == presetScheduler && presetScheduler != null));
        row.put("pending", String.valueOf(((java.util.Set) field(modelClass, model,
                "pendingKeys")).size()));
        row.put("released", String.valueOf(field(modelClass, model, "releasedKeys")));
        row.put("startedKeys", String.valueOf(field(modelClass, model, "startedKeys")));
        row.put("startedTasks", String.valueOf(((java.util.Set) field(modelClass, model,
                "startedTasks")).size()));
        row.put("runningJobs", String.valueOf(((Map) field(modelClass, model, "runningJobs")).size()));
        row.put("waiting", String.valueOf(((List) field(modelClass, model, "waitingTasks")).size()));
        row.put("events", String.valueOf(SchedulerBridge.EVENTS));
        row.put("network", String.valueOf(SchedulerBridge.NETWORK));
        row.put("result", String.valueOf(result));
        row.put("state", state(modelClass, model));
        row.put("thrown", thrown);
        return row;
    }

    private static Object invoke(Object model, Class<?> modelClass, Class<?> taskClass,
            Object task, String kind) throws Exception {
        if (kind.startsWith("ensure")) {
            model.getClass().getMethod("ensureSearchRuntime").invoke(model);
            return null;
        }
        if (kind.startsWith("advance")) {
            modelClass.getMethod("scheduleAdvance$lambda$0$0", modelClass, taskClass)
                    .invoke(null, model, task);
            return null;
        }
        if (kind.startsWith("timeout")) {
            modelClass.getMethod("scheduleTimeout$lambda$0$0$0", modelClass, taskClass)
                    .invoke(null, model, task);
            return null;
        }
        if (kind.equals("request")) {
            Method request = modelClass.getDeclaredMethod("request",
                    Class.forName("androidx.lifecycle.LiveData"),
                    kotlin.jvm.functions.Function1.class, kotlin.coroutines.Continuation.class);
            request.setAccessible(true);
            return request.invoke(model, new android_lifecycle_LiveData(),
                    new Function1Double(), new ContinuationDouble());
        }
        if (kind.equals("iqiyi")) {
            return modelClass.getMethod("fetchIqiyiSuggestions", String.class,
                    kotlin.coroutines.Continuation.class)
                    .invoke(model, "keyword", new ContinuationDouble());
        }
        if (kind.equals("tencent")) {
            return modelClass.getMethod("fetchTencentSuggestions", String.class,
                    kotlin.coroutines.Continuation.class)
                    .invoke(model, "keyword", new ContinuationDouble());
        }
        throw new IllegalArgumentException("unknown case kind " + kind);
    }

    /** The LiveData double lives in a package that cannot be imported from the default package. */
    private static final class android_lifecycle_LiveData extends androidx.lifecycle.LiveData {
    }

    private static String describe(Throwable error) {
        Throwable cause = error;
        while (cause instanceof java.lang.reflect.InvocationTargetException
                && cause.getCause() != null) {
            cause = cause.getCause();
        }
        return cause.getClass().getName() + ": " + String.valueOf(cause.getMessage());
    }

    private static String executorInfo(Object executor) {
        if (executor == null) {
            return "null";
        }
        ThreadPoolExecutor pool = (ThreadPoolExecutor) executor;
        return pool.getCorePoolSize() + "/" + pool.getMaximumPoolSize() + "/"
                + pool.getKeepAliveTime(TimeUnit.SECONDS) + "/"
                + pool.getQueue().getClass().getSimpleName() + "/" + pool.isShutdown();
    }

    private static String schedulerInfo(Object scheduler) {
        if (scheduler == null) {
            return "null";
        }
        return "shutdown=" + ((ScheduledExecutorService) scheduler).isShutdown();
    }

    /**
     * Name and daemon flag of the thread the pool's factory produces.
     *
     * <p>Requires {@code --add-opens java.base/java.util.concurrent=ALL-UNNAMED}; the class of the
     * factory itself differs between the two sides (synthetic vs named) and is not compared.
     */
    private static String factoryInfo(Object executor) {
        if (executor == null) {
            return "null";
        }
        try {
            // Executors.newSingleThreadScheduledExecutor returns a delegate wrapper, so the pool
            // itself is reached through the delegate's executor field.
            ThreadPoolExecutor pool = executor instanceof ThreadPoolExecutor
                    ? (ThreadPoolExecutor) executor : unwrapPool(executor);
            if (pool == null) {
                return "not-a-pool:" + executor.getClass().getName();
            }
            Field field = ThreadPoolExecutor.class.getDeclaredField("threadFactory");
            field.setAccessible(true);
            ThreadFactory factory = (ThreadFactory) field.get(pool);
            Thread thread = factory.newThread(new Runnable() {
                @Override
                public void run() {
                }
            });
            return thread.getName() + ":" + thread.isDaemon();
        } catch (Throwable error) {
            return "factory-error:" + error.getClass().getSimpleName();
        }
    }

    /** The pool behind a delegate wrapper, or null when the wrapper holds none. */
    private static ThreadPoolExecutor unwrapPool(Object wrapper) {
        for (Class<?> type = wrapper.getClass(); type != null; type = type.getSuperclass()) {
            for (Field field : type.getDeclaredFields()) {
                try {
                    field.setAccessible(true);
                    Object value = field.get(wrapper);
                    if (value instanceof ThreadPoolExecutor) {
                        return (ThreadPoolExecutor) value;
                    }
                } catch (Throwable ignored) {
                    // field not readable; keep looking
                }
            }
        }
        return null;
    }

    private static Object newTask(URLClassLoader side, String sourceKey, String token)
            throws Exception {
        Class<?> taskClass = Class.forName(TASK, true, side);
        Constructor<?> ctor = taskClass.getConstructor(String.class, String.class, String.class,
                String.class);
        // The released constructor order is (sourceKey, sourceName, word, token).
        return ctor.newInstance(sourceKey, "Source " + sourceKey, "query", token);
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