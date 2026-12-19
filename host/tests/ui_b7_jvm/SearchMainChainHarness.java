import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.atomic.AtomicInteger;
import sun.misc.Unsafe;

import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.Movie;
import com.github.tvbox.osc.bean.Movie$Video;
import com.github.tvbox.osc.bean.SourceBean;
import com.orhanobut.hawk.Hawk;
import core.ui.fixture.ContinuationDouble;
import core.ui.fixture.DispatcherDouble;
import core.ui.fixture.FakeStateFlow;
import core.ui.fixture.JobDouble;
import core.ui.fixture.RecordingScheduler;
import core.ui.fixture.SchedulerBridge;

/**
 * Runs the B7h {@code SearchViewModel} main-chain members against one side JAR.
 *
 * <p>The view model is allocated with {@link Unsafe} (the Kotlin constructor never runs) and its
 * {@code _state} cell receives a {@link FakeStateFlow} over a real {@code SearchUiState}, so the
 * released {@code update { } } retry loops execute their own bytecode. The coroutine builders,
 * the scoped-coroutine builder, the timeout helper and the dispatcher lookup are doubles that
 * record their calls and return scripted values without running their blocks; the API config,
 * the visibility seam, the bean nodes and the detail view model are desk-JVM ports.
 */
public final class SearchMainChainHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.SearchViewModel";
    private static final String TASK = "com.github.tvbox.osc.mobile.data.SearchViewModel$SearchTask";
    private static final String STATE = "com.github.tvbox.osc.mobile.data.SearchUiState";
    private static final String TRENDING = "com.github.tvbox.osc.mobile.data.TrendingState";
    private static final String GROUP = "com.github.tvbox.osc.mobile.data.TrendingGroup";
    private static final String ENTRY = "com.github.tvbox.osc.mobile.data.SourceSearchEntry";
    private static Unsafe unsafe;

    private SearchMainChainHarness() {
    }

    public static void main(String[] args) throws Exception {
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true);
        unsafe = (Unsafe) field.get(null);
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(args[1]).toUri().toURL()},
                SearchMainChainHarness.class.getClassLoader());
        List<Map<String, String>> rows = new ArrayList<Map<String, String>>();
        for (String[] scenario : SCENARIOS) {
            rows.add(run(side, scenario[0], scenario[1]));
        }
        Files.write(Paths.get(args[0]), json(rows).getBytes(StandardCharsets.UTF_8));
        side.close();
    }

    /** case name, case kind. */
    private static final String[][] SCENARIOS = {
            {"trending-stale", "trendingStale"},
            {"trending-complete", "trendingComplete"},
            {"input-blank", "inputBlank"},
            {"input-text", "inputText"},
            {"input-null-job", "inputNullJob"},
            {"suggest-collect", "suggestCollect"},
            {"suggest-suspend", "suggestSuspend"},
            {"suggest-resume", "suggestResume"},
            {"items-io", "itemsIo"},
            {"items-dispatcher", "itemsDispatcher"},
            {"items-empty", "itemsEmpty"},
            {"items-failure", "itemsFailure"},
            {"items-cancel", "itemsCancel"},
            {"quick-blank-word", "quickBlankWord"},
            {"quick-blank-group", "quickBlankGroup"},
            {"quick-items", "quickItems"},
            {"quick-failure", "quickFailure"},
            {"source-token-mismatch", "sourceTokenMismatch"},
            {"source-not-pending", "sourceNotPending"},
            {"source-complete", "sourceComplete"},
            {"source-token-moved", "sourceTokenMoved"},
            {"source-suspend", "sourceSuspend"},
            {"source-resume", "sourceResume"},
            {"resume-not-paused", "resumeNotPaused"},
            {"resume-empty", "resumeEmpty"},
            {"resume-tasks", "resumeTasks"},
            {"begin-group", "beginGroup"},
            {"begin-only-default", "beginOnlyDefault"},
            {"begin-ordered", "beginOrdered"},
            {"begin-empty", "beginEmpty"},
            {"begin-visible-empty", "beginVisibleEmpty"},
    };

    private static Map<String, String> run(URLClassLoader side, String name, String kind)
            throws Exception {
        Map<String, String> row = new LinkedHashMap<String, String>();
        row.put("name", name);
        SchedulerBridge.reset();
        Hawk.reset();
        Class<?> modelClass = Class.forName(OWNER, true, side);
        Class<?> taskClass = Class.forName(TASK, true, side);
        Class<?> stateClass = Class.forName(STATE, true, side);
        Class<?> trendingClass = Class.forName(TRENDING, true, side);
        Class<?> groupClass = Class.forName(GROUP, true, side);
        Class<?> entryClass = Class.forName(ENTRY, true, side);
        Object model = unsafe.allocateInstance(modelClass);
        seed(modelClass, model);

        List<Object> groups = new ArrayList<Object>();
        if (kind.startsWith("trending")) {
            if (kind.equals("trendingStale")) {
                groups.add(newGroup(groupClass, "g-empty", "Empty", new ArrayList<String>()));
                List<Object> filled = new ArrayList<Object>();
                filled.add("item-1");
                groups.add(newGroup(groupClass, "g-full", "Full", filled));
            } else {
                List<Object> filled = new ArrayList<Object>();
                filled.add("item-1");
                groups.add(newGroup(groupClass, "g-full", "Full", filled));
            }
        } else {
            List<Object> filled = new ArrayList<Object>();
            filled.add("item-1");
            groups.add(newGroup(groupClass, "g-full", "Full", filled));
        }

        Object trending = trendingClass.getConstructor(boolean.class, boolean.class, List.class)
                .newInstance(false, false, groups);
        List<String> tabs = new ArrayList<String>();
        tabs.add("tab-0");
        List<String> history = new ArrayList<String>();
        history.add("history-entry");
        List<String> suggestions = new ArrayList<String>();
        suggestions.add("pending-suggestion");
        Map<String, Object> results = new LinkedHashMap<String, Object>();
        Set<String> blocked = new HashSet<String>();
        int trendingCat = kind.equals("trendingComplete") ? 2 : 1;
        boolean onlyDefault = kind.equals("beginOnlyDefault");
        Object state = stateClass.getConstructor(String.class, String.class, boolean.class,
                List.class, int.class, Map.class, List.class, List.class, int.class, int.class,
                int.class, String.class, boolean.class, trendingClass, List.class, boolean.class,
                boolean.class, Set.class, boolean.class)
                .newInstance("typed-input", "chosen-keyword", true, tabs, 0, results,
                        new ArrayList<String>(), history, 0, 0, trendingCat, "group-a", false,
                        trending, suggestions, false, true, blocked, onlyDefault);
        FakeStateFlow flow = new FakeStateFlow(state);
        set(modelClass, model, "_state", flow);
        set(modelClass, model, "state", flow);
        set(modelClass, model, "mainHandler$delegate", new LazyValue(new android.os.Handler()));
        set(modelClass, model, "searchTokenSeq", new AtomicInteger(7));

        Object task = taskClass.getConstructor(String.class, String.class, String.class,
                String.class).newInstance("source-a", "Source A", "query", "7");
        Object suggestJob = null;
        Object trendingJob = null;
        if (kind.equals("inputBlank") || kind.equals("inputText")) {
            suggestJob = new JobDouble();
        }
        if (kind.equals("trendingStale") || kind.equals("trendingComplete")) {
            trendingJob = new JobDouble();
        }
        set(modelClass, model, "suggestJob", suggestJob);
        set(modelClass, model, "trendingJob", trendingJob);
        set(modelClass, model, "currentToken", kind.equals("sourceTokenMismatch") ? "other" : "7");

        if (kind.equals("resumeTasks")) {
            Set<String> pending = new HashSet<String>();
            pending.add("source-a");
            pending.add("source-b");
            set(modelClass, model, "pendingKeys", pending);
            results.put("source-a", entryClass.getConstructor(String.class, String.class,
                    boolean.class, List.class)
                    .newInstance("source-a", "Source A", false, new ArrayList<String>()));
            set(modelClass, model, "searchPaused", true);
            set(modelClass, model, "searchScheduler", new RecordingScheduler());
        }
        if (kind.equals("resumeEmpty")) {
            set(modelClass, model, "searchPaused", true);
            set(modelClass, model, "searchScheduler", new RecordingScheduler());
        }
        if (kind.startsWith("source") && !kind.equals("sourceTokenMismatch")) {
            Set<String> pending = new HashSet<String>();
            if (!kind.equals("sourceNotPending")) {
                pending.add("source-a");
            }
            set(modelClass, model, "pendingKeys", pending);
            Set<Object> startedTasks = new HashSet<Object>();
            startedTasks.add(task);
            set(modelClass, model, "startedTasks", startedTasks);
            Map<String, Object> running = new HashMap<String, Object>();
            running.put("source-a", new JobDouble());
            set(modelClass, model, "runningJobs", running);
        }
        if (kind.equals("itemsDispatcher")) {
            set(modelClass, model, "searchDispatcher", new DispatcherDouble());
        }
        if (kind.startsWith("begin")) {
            // Keep the advance/timeout timers recorded instead of threaded, so no delayed runnable
            // from one side can land in the shared observation log of the other side.
            set(modelClass, model, "searchScheduler", new RecordingScheduler());
        }
        if (kind.equals("beginOnlyDefault")) {
            ApiConfig.script(sources(true, true, true), new SourceBean("source-a", "Source A", true));
        }
        if (kind.equals("beginGroup")) {
            ApiConfig.script(sources(true, true, true), new SourceBean("source-a", "Source A", true));
        }
        if (kind.equals("beginOrdered")) {
            ApiConfig.script(sources(true, true, true), new SourceBean("source-b", "Source B", true));
            blocked.add("source-c");
        }
        if (kind.equals("beginEmpty")) {
            ApiConfig.script(sources(true, true, true), null);
            blocked.add("source-a");
            blocked.add("source-b");
            blocked.add("source-c");
        }
        if (kind.equals("beginVisibleEmpty")) {
            ApiConfig.script(sources(true, true, true), new SourceBean("source-a", "Source A", true));
            SchedulerBridge.visibilityEmpty = true;
        }

        scriptSideEffects(kind, model, modelClass);

        String thrown = "";
        Object result = null;
        try {
            result = invoke(model, modelClass, task, kind);
        } catch (Throwable error) {
            thrown = describe(error);
        }

        row.put("state", stateOf(modelClass, model));
        row.put("block", describe(SchedulerBridge.lastBlock, model));
        row.put("blockTimeout", describe(SchedulerBridge.lastTimeoutBlock, model));
        row.put("cont", describeCont(SchedulerBridge.lastContinuation, model, task));
        row.put("suggestJob", jobOf(field(modelClass, model, "suggestJob"), suggestJob));
        row.put("trendingJob", jobOf(field(modelClass, model, "trendingJob"), trendingJob));
        row.put("pending", String.valueOf(((Set) field(modelClass, model, "pendingKeys")).size()));
        row.put("startedKeys", String.valueOf(field(modelClass, model, "startedKeys")));
        row.put("startedTasks", String.valueOf(((Set) field(modelClass, model,
                "startedTasks")).size()));
        row.put("jobs", String.valueOf(((Map) field(modelClass, model, "runningJobs")).keySet()));
        row.put("waiting", tasksOf((List) field(modelClass, model, "waitingTasks"), modelClass));
        row.put("token", String.valueOf(field(modelClass, model, "currentToken")));
        row.put("paused", String.valueOf(field(modelClass, model, "searchPaused")));
        row.put("scheduler", String.valueOf(field(modelClass, model, "searchScheduler") == null
                ? "null" : "set"));
        row.put("executor", String.valueOf(field(modelClass, model, "searchExecutor") == null
                ? "null" : "set"));
        row.put("events", String.valueOf(SchedulerBridge.EVENTS));
        row.put("network", String.valueOf(SchedulerBridge.NETWORK));
        Object marker = kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt
                .getCOROUTINE_SUSPENDED();
        row.put("result", result == marker ? "COROUTINE_SUSPENDED" : render(result));
        row.put("thrown", thrown);
        shutdown(modelClass, model);
        return row;
    }

    private static List<SourceBean> sources(boolean first, boolean second, boolean third) {
        List<SourceBean> list = new ArrayList<SourceBean>();
        list.add(new SourceBean("source-a", "Source A", first));
        list.add(new SourceBean("source-b", "Source B", second));
        list.add(new SourceBean("source-c", "Source C", third));
        // A source the visibility seam reports but the fan-out must drop: it keeps the searchable
        // filter observable, so a mutation that skips the flag is detected.
        list.add(new SourceBean("source-d", "Source D", false));
        return list;
    }

    /** Scripts the doubles each case needs; the XML payload and failures live here. */
    private static void scriptSideEffects(String kind, Object model, Class<?> modelClass) {
        if (kind.equals("suggestCollect")) {
            SchedulerBridge.coroutineScopeResult = "SCOPE-RESULT";
            SchedulerBridge.coroutineScopeHook = block -> {
                try {
                    Field field = block.getClass().getDeclaredField("$merged");
                    field.setAccessible(true);
                    Set<String> merged = (Set<String>) field.get(block);
                    for (int index = 0; index < 20; index++) {
                        merged.add("suggestion-" + index);
                    }
                } catch (ReflectiveOperationException error) {
                    throw new IllegalStateException(error);
                }
            };
        }
        if (kind.equals("suggestResume")) {
            SchedulerBridge.coroutineScopeResult = "SCOPE-RESULT";
        }
        if (kind.equals("sourceTokenMoved")) {
            SchedulerBridge.timeoutResult = vendor();
            SchedulerBridge.timeoutAction = () -> {
                try {
                    // Move the token while the request is "in flight" so the post-fetch guard trips.
                    Field field = modelClass.getDeclaredField("currentToken");
                    field.setAccessible(true);
                    field.set(model, "moved");
                } catch (ReflectiveOperationException error) {
                    throw new IllegalStateException(error);
                }
            };
            return;
        }
        if (kind.equals("itemsIo") || kind.equals("sourceComplete")
                || kind.equals("sourceResume") || kind.equals("sourceSuspend")) {
            SchedulerBridge.timeoutResult = vendor();
        }
        if (kind.equals("itemsDispatcher")) {
            SchedulerBridge.timeoutResult = vendor();
        }
        if (kind.equals("itemsEmpty")) {
            SchedulerBridge.timeoutResult = new AbsXml();
        }
        if (kind.equals("itemsFailure") || kind.equals("quickFailure")) {
            SchedulerBridge.timeoutAction = () -> {
                throw new IllegalStateException("scripted failure");
            };
        }
        if (kind.equals("itemsCancel")) {
            SchedulerBridge.timeoutAction = () -> {
                throw new java.util.concurrent.CancellationException("scripted cancel");
            };
        }
        if (kind.equals("quickItems")) {
            SchedulerBridge.timeoutResult = vendor();
        }
    }

    /** A payload with a blank id, a duplicate id and two good entries. */
    private static AbsXml vendor() {
        List<Object> videos = new ArrayList<Object>();
        videos.add(new Movie$Video(null, "Null Id", "", "", 2020, "", "", "", ""));
        videos.add(new Movie$Video("  ", "Blank Id", "", "", 2021, "", "", "", ""));
        videos.add(new Movie$Video("v1", "First", "p1.png", "note-1", 2022, "movie", "CN", "t1",
                "act1"));
        videos.add(new Movie$Video("v1", "First duplicate", "p1b.png", "note-1b", 1999, "tv", "US",
                "t1b", "act1b"));
        videos.add(new Movie$Video("v2", "Second", "p2.png", "note-2", 2023, "anime", "JP", "t2",
                "act2"));
        Movie movie = new Movie();
        movie.videoList = videos;
        AbsXml xml = new AbsXml();
        xml.movie = movie;
        return xml;
    }

    private static Object invoke(Object model, Class<?> modelClass, Object task, String kind)
            throws Exception {
        if (kind.equals("trendingStale")) {
            modelClass.getMethod("loadTrending", boolean.class).invoke(model, false);
            return null;
        }
        if (kind.equals("trendingComplete")) {
            modelClass.getMethod("loadTrending", boolean.class).invoke(model, true);
            return null;
        }
        if (kind.equals("inputBlank")) {
            modelClass.getMethod("onInput", String.class).invoke(model, "   ");
            return null;
        }
        if (kind.equals("inputText")) {
            modelClass.getMethod("onInput", String.class).invoke(model, "typed text");
            return null;
        }
        if (kind.equals("inputNullJob")) {
            modelClass.getMethod("onInput", String.class).invoke(model, "typed text");
            return null;
        }
        if (kind.equals("suggestCollect") || kind.equals("suggestSuspend")) {
            return modelClass.getMethod("fetchSuggestions", String.class,
                    kotlin.coroutines.Continuation.class)
                    .invoke(model, "keyword", new ContinuationDouble());
        }
        if (kind.equals("suggestResume")) {
            Object first = modelClass.getMethod("fetchSuggestions", String.class,
                    kotlin.coroutines.Continuation.class)
                    .invoke(model, "keyword", new ContinuationDouble());
            Object cont = SchedulerBridge.lastContinuation;
            Class<?> contClass = cont.getClass();
            Field label = contClass.getDeclaredField("label");
            label.setAccessible(true);
            label.setInt(cont, label.getInt(cont) | 0x80000000);
            Field spilled = contClass.getDeclaredField("result");
            spilled.setAccessible(true);
            // The resumed value is what the scope builder completed with, not the marker.
            spilled.set(cont, "SCOPE-RESULT");
            SchedulerBridge.event("resume.marker." + String.valueOf(first));
            return modelClass.getMethod("fetchSuggestions", String.class,
                    kotlin.coroutines.Continuation.class).invoke(model, "keyword", cont);
        }
        if (kind.startsWith("items")) {
            return modelClass.getMethod("fetchSourceItems", String.class, String.class,
                    String.class, kotlin.coroutines.Continuation.class)
                    .invoke(model, "source-a", "query", "7", new ContinuationDouble());
        }
        if (kind.startsWith("quick")) {
            String word = kind.equals("quickBlankWord") ? "   " : "query";
            String group = kind.equals("quickBlankGroup") ? "   " : "source-a";
            return modelClass.getMethod("quickSearch", String.class, String.class,
                    kotlin.coroutines.Continuation.class)
                    .invoke(model, word, group, new ContinuationDouble());
        }
        if (kind.equals("sourceSuspend")) {
            return modelClass.getMethod("runSource", Class.forName(TASK),
                    kotlin.coroutines.Continuation.class).invoke(model, task,
                    new ContinuationDouble());
        }
        if (kind.equals("sourceResume")) {
            Object first = modelClass.getMethod("runSource", Class.forName(TASK),
                    kotlin.coroutines.Continuation.class).invoke(model, task,
                    new ContinuationDouble());
            Object cont = SchedulerBridge.lastContinuation;
            Class<?> contClass = cont.getClass();
            Field label = contClass.getDeclaredField("label");
            label.setAccessible(true);
            label.setInt(cont, label.getInt(cont) | 0x80000000);
            Field spilled = contClass.getDeclaredField("result");
            spilled.setAccessible(true);
            spilled.set(cont, new ArrayList<Object>());
            SchedulerBridge.event("resume.marker." + String.valueOf(first));
            return modelClass.getMethod("runSource", Class.forName(TASK),
                    kotlin.coroutines.Continuation.class).invoke(model, task, cont);
        }
        if (kind.startsWith("source")) {
            return modelClass.getMethod("runSource", Class.forName(TASK),
                    kotlin.coroutines.Continuation.class).invoke(model, task,
                    new ContinuationDouble());
        }
        if (kind.startsWith("resume")) {
            modelClass.getMethod("resumeSearch").invoke(model);
            return null;
        }
        if (kind.equals("beginGroup")) {
            modelClass.getMethod("beginSearch", String.class, String.class)
                    .invoke(model, "query", "source-b");
            return null;
        }
        if (kind.equals("beginOnlyDefault") || kind.equals("beginOrdered")
                || kind.equals("beginEmpty") || kind.equals("beginVisibleEmpty")) {
            modelClass.getMethod("beginSearch", String.class, String.class)
                    .invoke(model, "query", null);
            return null;
        }
        throw new IllegalArgumentException("unknown case kind " + kind);
    }

    private static Object newGroup(Class<?> groupClass, String key, String label, List items)
            throws Exception {
        return groupClass.getConstructor(String.class, String.class, List.class)
                .newInstance(key, label, items);
    }

    private static String describe(Throwable error) {
        Throwable cause = error;
        while (cause instanceof java.lang.reflect.InvocationTargetException
                && cause.getCause() != null) {
            cause = cause.getCause();
        }
        return cause.getClass().getName() + ": " + String.valueOf(cause.getMessage());
    }

    private static String describe(Object value, Object model) {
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
            } else {
                rows.add(field.getName() + "=" + render(captured));
            }
        }
        java.util.Collections.sort(rows);
        return value.getClass().getName() + "{" + String.join(", ", rows) + "}";
    }

    private static String describeCont(Object value, Object model, Object task) {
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
            } else if (captured == task) {
                rows.add(field.getName() + "=task");
            } else {
                rows.add(field.getName() + "=" + render(captured));
            }
        }
        java.util.Collections.sort(rows);
        return value.getClass().getName() + "{" + String.join(", ", rows) + "}";
    }

    private static String jobOf(Object value, Object preset) {
        if (value == null) {
            return "null";
        }
        if (!(value instanceof JobDouble)) {
            return value.getClass().getName();
        }
        JobDouble job = (JobDouble) value;
        return (value == preset ? "preset" : "new") + "/cancelled=" + job.cancelled
                + "/cause=" + String.valueOf(job.cause);
    }

    private static String tasksOf(List waiting, Class<?> modelClass) {
        List<String> rows = new ArrayList<String>();
        for (Object element : waiting) {
            try {
                rows.add(String.valueOf(element.getClass().getMethod("getSourceKey").invoke(element))
                        + "|"
                        + String.valueOf(element.getClass().getMethod("getSourceName")
                                .invoke(element))
                        + "|"
                        + String.valueOf(element.getClass().getMethod("getWord").invoke(element))
                        + "|"
                        + String.valueOf(element.getClass().getMethod("getToken").invoke(element)));
            } catch (ReflectiveOperationException error) {
                rows.add("unreadable:" + error.getClass().getSimpleName());
            }
        }
        return String.valueOf(rows);
    }

    private static void shutdown(Class<?> modelClass, Object model) throws Exception {
        Object scheduler = field(modelClass, model, "searchScheduler");
        if (scheduler instanceof java.util.concurrent.ExecutorService) {
            ((java.util.concurrent.ExecutorService) scheduler).shutdownNow();
        }
        Object executor = field(modelClass, model, "searchExecutor");
        if (executor instanceof java.util.concurrent.ExecutorService) {
            ((java.util.concurrent.ExecutorService) executor).shutdownNow();
        }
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
            if (type == Map.class) {
                field.set(model, new HashMap());
            } else if (type == Set.class) {
                field.set(model, new HashSet());
            } else if (type == List.class) {
                field.set(model, new ArrayList());
            } else if (type == java.util.concurrent.atomic.AtomicInteger.class) {
                field.set(model, new AtomicInteger(0));
            } else if (type == HashMap.class) {
                field.set(model, new HashMap<String, Object>());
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

    /**
     * Renders a captured value without exposing JVM identity hashes.
     *
     * <p>Data classes and bean nodes keep their real {@code toString} (identical on both sides);
     * doubles and holders degrade to their class name, and collections to their size, because the
     * two replay sides are separate object graphs.
     */
    private static String render(Object value) {
        if (value == null) {
            return "null";
        }
        if (value instanceof CharSequence || value instanceof Number
                || value instanceof Boolean || value instanceof Enum) {
            return String.valueOf(value);
        }
        if (value instanceof java.util.Collection) {
            return "size:" + ((java.util.Collection<?>) value).size();
        }
        if (declaresToString(value.getClass())) {
            return String.valueOf(value);
        }
        return value.getClass().getName();
    }

    /** True when the class (or a superclass) declares its own {@code toString}. */
    private static boolean declaresToString(Class<?> type) {
        for (Class<?> current = type; current != null && current != Object.class;
                current = current.getSuperclass()) {
            try {
                current.getDeclaredMethod("toString");
                return true;
            } catch (NoSuchMethodException ignored) {
                // keep walking up the hierarchy
            }
        }
        return false;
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
