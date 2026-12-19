package com.github.tvbox.osc.mobile.data;

import androidx.lifecycle.LiveData;
import androidx.lifecycle.ViewModel;
import androidx.lifecycle.ViewModelKt;
import com.github.catvod.crawler.JsLoader;
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.util.HistoryHelper;
import com.lzy.okgo.OkGo;
import com.orhanobut.hawk.Hawk;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.SynchronousQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.ThreadFactory;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import kotlin.Pair;
import kotlin.coroutines.Continuation;
import kotlin.TuplesKt;
import kotlin.collections.CollectionsKt___CollectionsKt;
import kotlin.collections.CollectionsKt__CollectionsJVMKt;
import kotlin.collections.CollectionsKt__CollectionsKt;
import kotlin.collections.CollectionsKt__IterablesKt;
import kotlin.collections.CollectionsKt__MutableCollectionsKt;
import kotlin.collections.MapsKt__MapsJVMKt;
import kotlin.collections.MapsKt__MapsKt;
import kotlin.collections.SetsKt__SetsKt;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.internal.Intrinsics;
import kotlin.text.StringsKt__StringsKt;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.Dispatchers;
import kotlinx.coroutines.ExecutorsKt;
import kotlinx.coroutines.ExecutorCoroutineDispatcher;
import kotlinx.coroutines.Job;
import kotlinx.coroutines.TimeoutKt;
import kotlinx.coroutines.flow.MutableStateFlow;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Editable source for the UI search scheduler seam (S1-5) and the search history seam (S1-6b).
 *
 * <p>Only the nine migrated methods carry production implementations. Every other member is a
 * compile-only declaration whose body is discarded by {@code patch_ui13.stage_search_view}; the
 * field and method signatures exist so javac checks the emitted ABI against the released class.
 */
public final class SearchViewModel extends ViewModel {

    private static int SEARCH_MAX_THREADS;

    private ThreadPoolExecutor searchExecutor;
    private ExecutorCoroutineDispatcher searchDispatcher;
    private volatile boolean searchPaused;
    private final Set<String> releasedKeys;

    private volatile String currentToken;
    private final Set<String> pendingKeys;
    private final List<SearchViewModel$SearchTask> waitingTasks;
    private final Set<String> startedKeys;
    private final Set<SearchViewModel$SearchTask> startedTasks;
    private final Map<String, Job> runningJobs;
    private ScheduledExecutorService searchScheduler;
    private final MutableStateFlow<SearchUiState> _state;
    private Job suggestJob;
    private Job trendingJob;
    private final HashMap resultOrder;
    private final HashMap trendingCache;

    private final AtomicInteger orderCounter;

    // ---- B8: construction and class initialisation ---------------------------------
    // The released constructor builds the initial state ("" everywhere, one trending
    // category, empty collections), wraps every queue in its synchronised view, resolves the
    // main handler lazily and then publishes the persisted history, block list and
    // only-default flag before starting the first trending refresh.  Every field is assigned
    // here, so the compiled class declares no field initialiser.

    public static final SearchViewModel$Companion Companion;

    public static final int $stable;

    static {
        Companion = new SearchViewModel$Companion(null);
        $stable = 8;
        int sdk = android.os.Build.VERSION.SDK_INT;
        if (sdk >= 35) {
            SEARCH_MAX_THREADS = 24;
        } else if (sdk >= 30) {
            SEARCH_MAX_THREADS = 18;
        } else {
            SEARCH_MAX_THREADS = 12;
        }
    }

    public SearchViewModel() {
        super();
        // The data class defaults the two view modes to their persisted values, so the initial
        // state reads them here instead of hard-coding zero.
        int resultViewMode = ((Number) Hawk.get("mobile_search_view_mode", Integer.valueOf(0)))
                .intValue();
        int trendingViewMode = ((Number) Hawk.get("mobile_trending_view_mode", Integer.valueOf(0)))
                .intValue();
        MutableStateFlow<SearchUiState> flow =
                kotlinx.coroutines.flow.StateFlowKt.MutableStateFlow(new SearchUiState("", "", false,
                        CollectionsKt__CollectionsKt.emptyList(), 0, MapsKt__MapsKt.emptyMap(),
                        CollectionsKt__CollectionsKt.emptyList(),
                        CollectionsKt__CollectionsKt.emptyList(), resultViewMode,
                        trendingViewMode, 1, "", false,
                        new TrendingState(true, false, CollectionsKt__CollectionsKt.emptyList()),
                        CollectionsKt__CollectionsKt.emptyList(), false, false,
                        SetsKt__SetsKt.emptySet(), false));
        this._state = flow;
        this.state = kotlinx.coroutines.flow.FlowKt.asStateFlow(flow);
        this.resultOrder = new HashMap();
        this.orderCounter = new AtomicInteger(0);
        this.trendingCache = new HashMap();
        this.pendingKeys = java.util.Collections.synchronizedSet(new HashSet());
        this.waitingTasks = java.util.Collections.synchronizedList(new ArrayList());
        this.startedKeys = java.util.Collections.synchronizedSet(new HashSet());
        this.releasedKeys = java.util.Collections.synchronizedSet(new HashSet());
        this.runningJobs = java.util.Collections.synchronizedMap(new HashMap());
        this.startedTasks = java.util.Collections.synchronizedSet(new HashSet());
        this.searchTokenSeq = new AtomicInteger(0);
        this.mainHandler$delegate = kotlin.LazyKt__LazyJVMKt.lazy(
                new $$ExternalSynthetic$kp$79bba7b3a48b136c1696c9bfbdaa4018());
        this.currentToken = "";
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                    null, null, searchHistory(), 0, 0, 0, null, false, null, null, false, false,
                    blockedSources(),
                    Hawk.get("mobile_search_only_default", Boolean.FALSE), 0x1ff7f, null);
            if (flow.compareAndSet(current, next)) {
                break;
            }
        }
        loadTrending(false);
    }

    public final boolean submitTask(SearchViewModel$SearchTask task) {
        if (pendingKeys.contains(task.getSourceKey())
                && Intrinsics.areEqual(task.getToken(), currentToken)) {
            if (startedTasks.size() >= SEARCH_MAX_THREADS) {
                return false;
            }
            startedTasks.add(task);
            Job job = BuildersKt.launch$default(ViewModelKt.getViewModelScope(this), null, null,
                    new SearchViewModel$submitTask$1(this, task, null), 3, null);
            runningJobs.put(task.getSourceKey(), job);
            scheduleAdvance(task);
            scheduleTimeout(task);
            return true;
        }
        return false;
    }

    public final SearchViewModel$SearchTask takeNextTask(String token) {
        synchronized (waitingTasks) {
            while (!((Collection<?>) waitingTasks).isEmpty()) {
                SearchViewModel$SearchTask task = waitingTasks.remove(0);
                if (!Intrinsics.areEqual(task.getToken(), token)) {
                    continue;
                }
                if (!pendingKeys.contains(task.getSourceKey())) {
                    continue;
                }
                if (startedKeys.add(task.getSourceKey())) {
                    return task;
                }
            }
            return null;
        }
    }

    public final boolean startNextTask(String token) {
        if (!Intrinsics.areEqual(currentToken, token)) {
            return false;
        }
        SearchViewModel$SearchTask task = takeNextTask(token);
        if (task == null) {
            return false;
        }
        if (!submitTask(task)) {
            startedKeys.remove(task.getSourceKey());
            synchronized (waitingTasks) {
                waitingTasks.add(0, task);
            }
            return false;
        }
        return true;
    }

    public final boolean markFinished(String sourceKey, String token) {
        if (Intrinsics.areEqual(token, currentToken) && ((CharSequence) sourceKey).length() != 0) {
            synchronized (pendingKeys) {
                return pendingKeys.remove(sourceKey);
            }
        }
        return false;
    }

    public final void finishIfDone(String token) {
        if (!Intrinsics.areEqual(token, currentToken)) {
            return;
        }
        if (!((Collection<?>) pendingKeys).isEmpty()) {
            return;
        }
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                    null, null, null, 0, 0, 0, null, false, null, null, false, false, null, false,
                    0x7fffb, null);
            if (flow.compareAndSet(current, next)) {
                break;
            }
        }
        stopScheduler();
        cancelNetwork();
    }

    /** S1-6b: reads the persisted keyword list, defaulting to an empty list. */
    public final List searchHistory() {
        ArrayList stored = new ArrayList();
        ArrayList value = (ArrayList) Hawk.get("search_history", stored);
        return value != null ? value : CollectionsKt__CollectionsKt.emptyList();
    }

    /** S1-6b: drops one persisted keyword and republishes the shortened history. */
    public final void deleteHistoryItem(String word) {
        word.getClass();
        ArrayList list = new ArrayList(searchHistory());
        list.remove((Object) word);
        Hawk.put("search_history", list);
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0, null,
                    null, list, 0, 0, 0, null, false, null, null, false, false, null, false, 0x7ff7f,
                    null);
            if (flow.compareAndSet(current, next)) {
                return;
            }
        }
    }

    /** S1-6b: clears the persisted keyword list and republishes an empty history. */
    public final void clearHistory() {
        HistoryHelper.clearSearchHistory();
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0, null,
                    null, CollectionsKt__CollectionsKt.emptyList(), 0, 0, 0, null, false, null, null,
                    false, false, null, false, 0x7ff7f, null);
            if (flow.compareAndSet(current, next)) {
                return;
            }
        }
    }

    /**
     * S1-7: books one finished source search and republishes the search UI state.
     *
     * <p>The source order is recorded under {@code resultOrder} first, then the state is replaced
     * through the flow's compare-and-set retry loop. Only {@code results}, {@code tabs} and
     * {@code aggregated} change; ordering is delegated to the shipped
     * {@code publishResult$lambda$1$$inlined$sortedBy$1} comparator class, which keeps its released
     * DEX body.
     */
    public final void publishResult(SearchViewModel$SearchTask task, List items) {
        HashMap order = resultOrder;
        synchronized (order) {
            order.put(task.getSourceKey(), Integer.valueOf(orderCounter.getAndIncrement()));
        }
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            Map results = MapsKt__MapsKt.toMutableMap(current.getResults());
            results.put(task.getSourceKey(),
                    new SourceSearchEntry(task.getSourceKey(), task.getSourceName(), false, items));
            List tabs = CollectionsKt___CollectionsKt.toMutableList(current.getTabs());
            if (!((Collection) items).isEmpty()) {
                boolean listed = false;
                if (!((Collection) tabs).isEmpty()) {
                    for (Object element : tabs) {
                        if (Intrinsics.areEqual(((Pair) element).getFirst(), task.getSourceKey())) {
                            listed = true;
                            break;
                        }
                    }
                }
                if (!listed) {
                    tabs.add(TuplesKt.to(task.getSourceKey(), task.getSourceName()));
                }
            }
            ArrayList collected = new ArrayList();
            for (Object element : results.entrySet()) {
                Map.Entry entry = (Map.Entry) element;
                if (!((Collection) ((SourceSearchEntry) entry.getValue()).getItems()).isEmpty()) {
                    collected.add(entry);
                }
            }
            List ordered = CollectionsKt___CollectionsKt.sortedWith(collected,
                    new SearchViewModel$publishResult$lambda$1$$inlined$sortedBy$1(this));
            ArrayList aggregated = new ArrayList();
            for (Object element : ordered) {
                CollectionsKt__MutableCollectionsKt.addAll(aggregated,
                        ((SourceSearchEntry) ((Map.Entry) element).getValue()).getItems());
            }
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, tabs, 0, results,
                    aggregated, null, 0, 0, 0, null, false, null, null, false, false, null, false,
                    0x7ff97, null);
            if (flow.compareAndSet(current, next)) {
                return;
            }
        }
    }

    /**
     * S1-8: the persisted set of blocked source keys, empty when nothing is stored.
     *
     * <p>The stored value is read as an {@code ArrayList}, converted to a set and falls back to
     * {@code emptySet()} when the store holds nothing or returns null.
     */
    public final Set blockedSources() {
        ArrayList stored = new ArrayList();
        ArrayList value = Hawk.get("mobile_search_blocked_sources", stored);
        Set set = value != null ? CollectionsKt___CollectionsKt.toSet(value) : null;
        return set != null ? set : SetsKt__SetsKt.emptySet();
    }

    /**
     * S1-8: flips one source key in the persisted block list and republishes the state's
     * {@code blockedSources}.
     *
     * <p>A null key fails on {@code getClass()} before the store is touched.
     */
    public final void toggleSourceBlocked(String sourceKey) {
        sourceKey.getClass();
        Set blocked = CollectionsKt___CollectionsKt.toMutableSet(blockedSources());
        if (!blocked.add(sourceKey)) {
            blocked.remove(sourceKey);
        }
        Hawk.put("mobile_search_blocked_sources", new ArrayList(blocked));
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                    null, null, null, 0, 0, 0, null, false, null, null, false, false, blocked, false,
                    0x5ffff, null);
            if (flow.compareAndSet(current, next)) {
                return;
            }
        }
    }

    /**
     * S1-8: blocks every visible source, or unblocks all of them when {@code blocked} is false.
     *
     * <p>The visible-source lookup runs under a catch-all: a failing ApiConfig yields the empty
     * key list, and the unblock path replaces the keys with the empty list as well.
     */
    public final void setAllSourcesBlocked(boolean blocked) {
        List keys;
        try {
            List visible = SourceVisibilityKt.visibleSources(ApiConfig.get().getSourceBeanList());
            ArrayList mapped = new ArrayList();
            for (Object element : visible) {
                mapped.add(((SourceBean) element).getKey());
            }
            keys = mapped;
        } catch (Throwable error) {
            keys = CollectionsKt__CollectionsKt.emptyList();
        }
        if (!blocked) {
            keys = CollectionsKt__CollectionsKt.emptyList();
        }
        Hawk.put("mobile_search_blocked_sources", new ArrayList(keys));
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                    null, null, null, 0, 0, 0, null, false, null, null, false, false,
                    CollectionsKt___CollectionsKt.toSet(keys), false, 0x5ffff, null);
            if (flow.compareAndSet(current, next)) {
                return;
            }
        }
    }

    /** S1-8: persists whether only the default source may be searched and republishes it. */
    public final void setOnlyDefaultSource(boolean onlyDefault) {
        Hawk.put("mobile_search_only_default", Boolean.valueOf(onlyDefault));
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                    null, null, null, 0, 0, 0, null, false, null, null, false, false, null, onlyDefault,
                    0x3ffff, null);
            if (flow.compareAndSet(current, next)) {
                return;
            }
        }
    }

    /** S1-8: persists the trending view mode and republishes it. */
    public final void setTrendingViewMode(int mode) {
        Hawk.put("mobile_trending_view_mode", Integer.valueOf(mode));
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                    null, null, null, 0, mode, 0, null, false, null, null, false, false, null, false,
                    0x7fdff, null);
            if (flow.compareAndSet(current, next)) {
                return;
            }
        }
    }

    /** S1-8: toggles the result view mode between the two shipped layouts and persists it. */
    public final void toggleResultViewMode() {
        int mode = _state.getValue().getResultViewMode() == 0 ? 1 : 0;
        Hawk.put("mobile_search_view_mode", Integer.valueOf(mode));
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                    null, null, null, mode, 0, 0, null, false, null, null, false, false, null, false,
                    0x7feff, null);
            if (flow.compareAndSet(current, next)) {
                return;
            }
        }
    }
    // ---- B7a: trending labels, statistics formatting and view-state accessors -----

    private final kotlinx.coroutines.flow.StateFlow<SearchUiState> state;
    private final java.util.concurrent.atomic.AtomicInteger searchTokenSeq;
    private final kotlin.Lazy mainHandler$delegate;

    /** Rounds to one decimal and drops a trailing {@code .0}. */
    public final String trimZeros(double value) {
        double rounded = Math.rint(value * 10.0) / 10.0;
        long whole = (long) rounded;
        if ((double) whole == rounded) {
            return String.valueOf(whole);
        }
        return String.valueOf(rounded);
    }

    /** Books the next search token and makes it current. */
    public final String nextToken() {
        String token = String.valueOf(searchTokenSeq.incrementAndGet());
        currentToken = token;
        return token;
    }

    public final kotlinx.coroutines.flow.StateFlow<SearchUiState> getState() {
        return state;
    }

    public final android.os.Handler getMainHandler() {
        return (android.os.Handler) mainHandler$delegate.getValue();
    }

    /** Label of one trending category tab; {@code 0} and unknown values fall back to empty. */
    public final String trendingCategoryLabel(int category) {
        if (category == 1) {
            return "\u7535\u5f71";
        }
        if (category == 2) {
            return "\u5267\u96c6";
        }
        if (category == 3) {
            return "\u7efc\u827a";
        }
        if (category == 4) {
            return "\u5c11\u513f";
        }
        return "";
    }

    /** Formats {@code "label 1.2万"} style statistics, empty for non-positive values. */
    public final String formatStat(String label, double value) {
        if (value <= 0.0) {
            return "";
        }
        String stat;
        if (value >= 1.0E8) {
            stat = trimZeros(value / 1.0E8) + "\u4ebf";
        } else if (value >= 10000.0) {
            stat = trimZeros(value / 10000.0) + "\u4e07";
        } else {
            stat = trimZeros(value);
        }
        return label + " " + stat;
    }

    // ---- B7b: view-state write-back ------------------------------------------------
    // Every method below is one Kotlin `update { }` body. Kotlin compiles it into a
    // `_state.getValue()` / `copy$default` / `compareAndSet` retry loop, so the editable source
    // keeps that exact shape: the mask argument is the released one and the arguments it masks
    // out stay null/0.  Only the fields the mask clears are read from the arguments.

    public final void hideSuggestions() {
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                    null, null, null, 0, 0, 0, null, false, null, null, false, false, null, false,
                    0x6ffff, null);
            if (flow.compareAndSet(current, next)) {
                return;
            }
        }
    }

    /** Cancels the pending suggestion request, then resets the input side of the state. */
    public final void clearInput() {
        Job job = suggestJob;
        if (job != null) {
            kotlinx.coroutines.Job$DefaultImpls.cancel$default(job, null, 1, null);
        }
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, "", "", false,
                    CollectionsKt__CollectionsKt.emptyList(), 0,
                    MapsKt__MapsKt.emptyMap(), CollectionsKt__CollectionsKt.emptyList(), null,
                    0, 0, 0, null, false, null,
                    CollectionsKt__CollectionsKt.emptyList(), false, false, null, false,
                    0x6bf80, null);
            if (flow.compareAndSet(current, next)) {
                return;
            }
        }
    }

    /** Publishes the picked suggestion as the input, then runs the search with it. */
    public final void onSuggestionSelected(String keyword) {
        keyword.getClass();
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, keyword, null, false, null, 0,
                    null, null, null, 0, 0, 0, null, false, null,
                    CollectionsKt__CollectionsKt.emptyList(), false, false, null, false,
                    0x6bffe, null);
            if (flow.compareAndSet(current, next)) {
                search(keyword, null);
                return;
            }
        }
    }

    /** Selects a result tab; an out-of-range index is ignored. */
    public final void selectTab(int tab) {
        if (tab < 0 || tab >= _state.getValue().getTabs().size()) {
            return;
        }
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, tab,
                    null, null, null, 0, 0, 0, null, false, null, null, false, false, null, false,
                    0x7ffef, null);
            if (flow.compareAndSet(current, next)) {
                return;
            }
        }
    }

    /** Switches the trending group; selecting the current group is a no-op. */
    public final void selectTrendingGroup(String key) {
        key.getClass();
        if (Intrinsics.areEqual(_state.getValue().getTrendingGroupKey(), key)) {
            return;
        }
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                    null, null, null, 0, 0, 0, key, false, null, null, false, false, null, false,
                    0x7f7ff, null);
            if (flow.compareAndSet(current, next)) {
                return;
            }
        }
    }

    /** Switches the trending category, clears the group key and reloads the trending list. */
    public final void selectTrendingCat(int cat) {
        if (_state.getValue().getTrendingCat() == cat) {
            return;
        }
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                    null, null, null, 0, 0, cat, "", false, null, null, false, false, null, false,
                    0x7f3ff, null);
            if (flow.compareAndSet(current, next)) {
                loadTrending(false);
                return;
            }
        }
    }

    /** Rotates the trending layout through its four modes. */
    public final void cycleTrendingViewMode() {
        setTrendingViewMode((_state.getValue().getTrendingViewMode() + 1) % 4);
    }

    // ---- B7c: scheduler dispatch -------------------------------------------------
    // The released bodies hand the timer callback to R8 synthetic Runnable classes
    // (`$$ExternalSynthetic$kp$…`), which Java cannot name.  Each one is replaced by a named
    // nested class below and the synthetic class is retired by this batch.  Both schedule calls
    // sit inside Kotlin `runCatching { }`, so the failure is swallowed rather than propagated.

    public final void scheduleAdvance(SearchViewModel$SearchTask task) {
        ScheduledExecutorService scheduler = searchScheduler;
        if (scheduler == null) {
            return;
        }
        try {
            scheduler.schedule(new AdvanceRunnable(this, task), 3000L, TimeUnit.MILLISECONDS);
        } catch (Throwable ignored) {
            return;
        }
    }

    public final void scheduleTimeout(SearchViewModel$SearchTask task) {
        ScheduledExecutorService scheduler = searchScheduler;
        if (scheduler == null) {
            return;
        }
        try {
            scheduler.schedule(new TimeoutRunnable(this, task), 15000L, TimeUnit.MILLISECONDS);
        } catch (Throwable ignored) {
            return;
        }
    }

    /** Timeout callback body: the released code re-posts the check to the main handler. */
    public static final void scheduleTimeout$lambda$0$0(SearchViewModel model,
            SearchViewModel$SearchTask task) {
        model.getMainHandler().post(new TimeoutDispatch(model, task));
    }

    // ---- B7e: trending board dispatch ---------------------------------------------
    // The released body builds three (name, lazy fetch) pairs and maps each name to its Chinese
    // board label.  R8 had turned the three lazy fetches into synthetic Function0 classes; the
    // named classes at the end of this file replace them (the batch retires the synthetics).
    // A board that throws or comes back empty is skipped, and only the first 60 items are kept.

    public final List fetchTrending(int category) {
        try {
            List boards = CollectionsKt__CollectionsKt.listOf(new Object[]{
                    TuplesKt.to("alpha", new KomectBoard(this, category)),
                    TuplesKt.to("beta", new DoubanBoard(this, category)),
                    TuplesKt.to("gamma", new QuarkBoard(this, category))});
            Map labels = MapsKt__MapsKt.mapOf(new Pair[]{
                    TuplesKt.to("alpha", "\u699c\u5355A"),
                    TuplesKt.to("beta", "\u699c\u5355B"),
                    TuplesKt.to("gamma", "\u699c\u5355C")});
            ArrayList groups = new ArrayList();
            for (Object element : (Iterable) boards) {
                Pair board = (Pair) element;
                String name = (String) board.getFirst();
                kotlin.jvm.functions.Function0 fetch =
                        (kotlin.jvm.functions.Function0) board.getSecond();
                List items;
                try {
                    items = (List) fetch.invoke();
                } catch (Throwable error) {
                    items = CollectionsKt__CollectionsKt.emptyList();
                }
                if (items.isEmpty()) {
                    continue;
                }
                Object label = labels.get(name);
                groups.add(new TrendingGroup(name, label == null ? name : (String) label,
                        CollectionsKt___CollectionsKt.take(items, 60)));
            }
            return groups;
        } catch (Throwable error) {
            return CollectionsKt__CollectionsKt.emptyList();
        }
    }

    // ---- B7g: runtime creation, timer callbacks and suspend entry points -----------
    // ensureSearchRuntime builds the worker pool and the single-thread timer scheduler; the
    // released bodies used two R8 synthetic ThreadFactory classes, replaced by the named
    // factories at the end of this file.  The three suspend methods hand the shipped
    // continuation classes to the coroutine builder and return its result.

    public final void ensureSearchRuntime() {
        if (searchExecutor == null || searchExecutor.isShutdown()) {
            searchExecutor = new ThreadPoolExecutor(0, SEARCH_MAX_THREADS, 30L, TimeUnit.SECONDS,
                    new SynchronousQueue(), new SearchWorkerFactory());
            searchDispatcher = ExecutorsKt.from(searchExecutor);
        }
        if (searchScheduler == null || searchScheduler.isShutdown()) {
            searchScheduler = Executors.newSingleThreadScheduledExecutor(new SearchTimerFactory());
        }
    }

    /** Advance callback: releases one pending source key and starts the next queued task. */
    public static final void scheduleAdvance$lambda$0$0(SearchViewModel model,
            SearchViewModel$SearchTask task) {
        if (model.pendingKeys.contains(task.getSourceKey())) {
            if (model.releasedKeys.add(task.getSourceKey())) {
                model.startNextTask(task.getToken());
            }
        }
    }

    /** Timeout callback: finishes the task, cancels its job, publishes the empty result and advances. */
    public static final void scheduleTimeout$lambda$0$0$0(SearchViewModel model,
            SearchViewModel$SearchTask task) {
        try {
            if (model.markFinished(task.getSourceKey(), task.getToken())) {
                Job job = (Job) model.runningJobs.remove(task.getSourceKey());
                if (job != null) {
                    kotlinx.coroutines.Job$DefaultImpls.cancel$default(job, null, 1, null);
                }
                model.startedTasks.remove(task);
                model.publishResult(task, CollectionsKt__CollectionsKt.emptyList());
                model.startNextTask(task.getToken());
                model.finishIfDone(task.getToken());
            }
        } catch (Throwable ignored) {
            // the released body wraps the whole block in runCatching
        }
    }

    /** Observes one LiveData source for 25 seconds, mapping its value through {@code start}. */
    private final Object request(LiveData source, Function1 start, Continuation completion) {
        SearchViewModel$request$2 block = new SearchViewModel$request$2(start, source, null);
        return TimeoutKt.withTimeoutOrNull(25000L, block, completion);
    }

    public final Object fetchIqiyiSuggestions(String keyword, Continuation completion) {
        return BuildersKt.withContext(Dispatchers.getIO(),
                new SearchViewModel$fetchIqiyiSuggestions$2(keyword, null), completion);
    }

    public final Object fetchTencentSuggestions(String keyword, Continuation completion) {
        return BuildersKt.withContext(Dispatchers.getIO(),
                new SearchViewModel$fetchTencentSuggestions$2(keyword, null), completion);
    }

    /** Worker-pool thread factory; the released synthetic named its threads "mobile-search". */
    private static final class SearchWorkerFactory implements ThreadFactory {
        SearchWorkerFactory() {
        }

        @Override
        public Thread newThread(Runnable runnable) {
            Thread thread = new Thread(runnable, "mobile-search");
            thread.setDaemon(true);
            return thread;
        }
    }

    /** Timer-scheduler thread factory; the released synthetic used "mobile-search-timer". */
    private static final class SearchTimerFactory implements ThreadFactory {
        SearchTimerFactory() {
        }

        @Override
        public Thread newThread(Runnable runnable) {
            Thread thread = new Thread(runnable, "mobile-search-timer");
            thread.setDaemon(true);
            return thread;
        }
    }

    // ---- B7f: the three trending board fetchers ------------------------------------
    // Each fetcher picks its board's category literal (note Komect and Quark say 电视剧 where
    // trendingCategoryLabel says 剧集), asks the shipped HTTP helper, returns an empty list when
    // the response or a required node is missing, skips entries without a title, and builds a
    // TrendingItem whose origin line is the category label followed by 热榜.  org.json's checked
    // JSONException is rethrown unchanged through JsonErrors so the released propagation shape
    // stays (Kotlin does not declare it).

    public final List fetchDoubanTrending(int category) {
        String collection;
        if (category == 1) {
            collection = "movie_showing";
        } else if (category == 2) {
            collection = "tv_hot";
        } else if (category == 3) {
            collection = "tv_variety_show";
        } else {
            return CollectionsKt__CollectionsKt.emptyList();
        }
        String url = "https://m.douban.com/rexxar/api/v2/subject_collection/" + collection
                + "/items?start=0&count=20";
        JSONObject response = SearchViewModelKt.httpGetJson(url,
                MapsKt__MapsJVMKt.mapOf(TuplesKt.to("Referer", "https://movie.douban.com")),
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36");
        if (response == null) {
            return CollectionsKt__CollectionsKt.emptyList();
        }
        JSONArray items = response.optJSONArray("subject_collection_items");
        if (items == null) {
            return CollectionsKt__CollectionsKt.emptyList();
        }
        String label = trendingCategoryLabel(category);
        ArrayList out = new ArrayList();
        for (int index = 0; index < items.length(); index++) {
            JSONObject item = items.optJSONObject(index);
            if (item == null) {
                continue;
            }
            String title = item.optString("title");
            title.getClass();
            if (title.length() == 0) {
                continue;
            }
            JSONObject rating = item.optJSONObject("rating");
            double value = rating != null ? rating.optDouble("value", 0.0) : 0.0;
            double count = rating != null ? rating.optDouble("count", 0.0) : 0.0;
            String trimmed = trimZeros(value);
            JSONObject coverObject = item.optJSONObject("cover");
            String cover = coverObject != null ? coverObject.optString("url") : null;
            if (cover == null) {
                cover = "";
            }
            if (cover.length() == 0) {
                JSONObject pic = item.optJSONObject("pic");
                cover = pic != null ? pic.optString("large") : null;
                if (cover == null) {
                    cover = "";
                }
            }
            if (cover.length() == 0) {
                JSONObject pic = item.optJSONObject("pic");
                cover = pic != null ? pic.optString("normal") : null;
                if (cover == null) {
                    cover = "";
                }
            }
            String pv;
            if (Double.compare(value, 0.0) > 0) {
                pv = "\u8c46\u74e3 " + trimmed;
            } else {
                pv = formatStat("\u70ed\u5ea6", count);
            }
            String comment = item.optString("card_subtitle");
            comment.getClass();
            out.add(new TrendingItem(title, cover, pv, comment, label + "\u70ed\u699c"));
        }
        return out;
    }

    public final List fetchKomectTrending(int category) {
        String contentType;
        if (category == 1) {
            contentType = "\u7535\u5f71";
        } else if (category == 2) {
            contentType = "\u7535\u89c6\u5267";
        } else if (category == 3) {
            contentType = "\u7efc\u827a";
        } else if (category == 4) {
            contentType = "\u5c11\u513f";
        } else {
            return CollectionsKt__CollectionsKt.emptyList();
        }
        JSONObject body = new JSONObject();
        try {
            body.put("openId", "111");
            body.put("provCode", "42");
            body.put("licensedParty", "\u672a\u6765\u7535\u89c6");
            body.put("deviceType", "502090");
            JSONArray indexs = new JSONArray();
            JSONObject entry = new JSONObject();
            entry.put("contentType", contentType);
            entry.put("pageNum", 1);
            entry.put("pageSize", 20);
            indexs.put(entry);
            body.put("contentTypeIndexs", indexs);
        } catch (JSONException error) {
            throw JsonErrors.<RuntimeException>rethrow(error);
        }
        String payload = body.toString();
        payload.getClass();
        Map headers = MapsKt__MapsKt.mapOf(new Pair[]{
                TuplesKt.to("auth", "3637df52d98ce8815fe47bbe49fe6459"),
                TuplesKt.to("Origin", "https://msi.nsoap.komect.com"),
                TuplesKt.to("Referer", "https://msi.nsoap.komect.com/minitvH5/index.html"),
                TuplesKt.to("channelId", "H5")});
        JSONObject response = SearchViewModelKt.httpPostJson(
                "https://msi.nsoap.komect.com/msi/cbiz/dp/contentInfo/homePage/list",
                payload, headers, "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36");
        if (response == null) {
            return CollectionsKt__CollectionsKt.emptyList();
        }
        if (response.optInt("recode", 0) != 1) {
            return CollectionsKt__CollectionsKt.emptyList();
        }
        JSONObject data = response.optJSONObject("data");
        if (data == null) {
            return CollectionsKt__CollectionsKt.emptyList();
        }
        JSONArray items = data.optJSONArray("items");
        if (items == null) {
            return CollectionsKt__CollectionsKt.emptyList();
        }
        JSONObject first = items.optJSONObject(0);
        if (first == null) {
            return CollectionsKt__CollectionsKt.emptyList();
        }
        JSONArray list = first.optJSONArray("contentInfoList");
        if (list == null) {
            return CollectionsKt__CollectionsKt.emptyList();
        }
        String label = trendingCategoryLabel(category);
        ArrayList out = new ArrayList();
        for (int index = 0; index < list.length(); index++) {
            JSONObject item = list.optJSONObject(index);
            if (item == null) {
                continue;
            }
            String title = item.optString("dpContentName");
            title.getClass();
            if (title.length() == 0) {
                continue;
            }
            String cover = item.optString("dpContentPicUrl");
            cover.getClass();
            String pv = formatStat("\u64ad\u653e", item.optDouble("dpPlayCount", 0.0));
            String comment = item.optString("dpContentShortDesc");
            comment.getClass();
            out.add(new TrendingItem(title, cover, pv, comment, label + "\u70ed\u699c"));
        }
        return out;
    }

    public final List fetchQuarkTrending(int category) {
        String channel;
        if (category == 1) {
            channel = "\u7535\u5f71";
        } else if (category == 2) {
            channel = "\u7535\u89c6\u5267";
        } else if (category == 3) {
            channel = "\u7efc\u827a";
        } else {
            return CollectionsKt__CollectionsKt.emptyList();
        }
        LinkedHashMap params = MapsKt__MapsKt.linkedMapOf(new Pair[]{
                TuplesKt.to("method", "yingshi_list.getData"),
                TuplesKt.to("q", "default"),
                TuplesKt.to("hit", "20"),
                TuplesKt.to("fi_channel", channel),
                TuplesKt.to("vendor", "100002"),
                TuplesKt.to("belong", "other"),
                TuplesKt.to("start", "1"),
                TuplesKt.to("fi_rank_type", "\u6700\u65b0"),
                TuplesKt.to("fi_cate", "\u5168\u90e8"),
                TuplesKt.to("fi_area", "\u5168\u90e8"),
                TuplesKt.to("fi_year", "\u5168\u90e8"),
                TuplesKt.to("second_tag", "true"),
                TuplesKt.to("_", String.valueOf(System.currentTimeMillis()))});
        StringBuilder query = new StringBuilder();
        for (Object element : params.entrySet()) {
            Map.Entry entry = (Map.Entry) element;
            if (query.length() > 0) {
                query.append('&');
            }
            query.append(entry.getKey()).append('=')
                    .append(SearchViewModelKt.urlEncode((String) entry.getValue()));
        }
        JSONObject response = SearchViewModelKt.httpGetJson(
                "https://quark.sm.cn/api/rest?" + query, MapsKt__MapsKt.emptyMap(),
                "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36");
        if (response == null) {
            return CollectionsKt__CollectionsKt.emptyList();
        }
        JSONArray items = response.optJSONArray("item");
        if (items == null) {
            return CollectionsKt__CollectionsKt.emptyList();
        }
        String label = trendingCategoryLabel(category);
        ArrayList out = new ArrayList();
        for (int index = 0; index < items.length(); index++) {
            JSONObject item = items.optJSONObject(index);
            if (item == null) {
                continue;
            }
            String title = item.optString("title");
            title.getClass();
            if (title.length() == 0) {
                continue;
            }
            String cover = item.optString("src");
            cover.getClass();
            String pv = formatStat("\u70ed\u5ea6", item.optDouble("hot_score", 0.0));
            String comment = item.optString("episode_count");
            comment.getClass();
            out.add(new TrendingItem(title, cover, pv, comment, label + "\u70ed\u699c"));
        }
        return out;
    }

    /** Rethrows a checked org.json exception unchanged, as the shipped Kotlin body lets it go. */
    static final class JsonErrors {

        private JsonErrors() {
        }

        @SuppressWarnings("unchecked")
        static <T extends Throwable> RuntimeException rethrow(Throwable error) throws T {
            throw (T) error;
        }
    }

    /** Lazy fetch of the "alpha" board (Komect). */
    private static final class KomectBoard implements kotlin.jvm.functions.Function0 {
        private final SearchViewModel model;
        private final int category;

        KomectBoard(SearchViewModel model, int category) {
            this.model = model;
            this.category = category;
        }

        @Override
        public Object invoke() {
            return model.fetchKomectTrending(category);
        }
    }

    /** Lazy fetch of the "beta" board (Douban). */
    private static final class DoubanBoard implements kotlin.jvm.functions.Function0 {
        private final SearchViewModel model;
        private final int category;

        DoubanBoard(SearchViewModel model, int category) {
            this.model = model;
            this.category = category;
        }

        @Override
        public Object invoke() {
            return model.fetchDoubanTrending(category);
        }
    }

    /** Lazy fetch of the "gamma" board (Quark). */
    private static final class QuarkBoard implements kotlin.jvm.functions.Function0 {
        private final SearchViewModel model;
        private final int category;

        QuarkBoard(SearchViewModel model, int category) {
            this.model = model;
            this.category = category;
        }

        @Override
        public Object invoke() {
            return model.fetchQuarkTrending(category);
        }
    }

    // ---- B7d: runtime teardown and the search entry point -------------------------
    // These seven methods construct no continuation class and no synthetic helper: they only
    // touch the runtime fields, the running jobs and the view state.

    public final void stopScheduler() {
        ScheduledExecutorService scheduler = searchScheduler;
        if (scheduler != null) {
            scheduler.shutdownNow();
        }
        searchScheduler = null;
    }

    public final void stopSearchRuntime() {
        stopScheduler();
        List jobs;
        synchronized (runningJobs) {
            jobs = CollectionsKt___CollectionsKt.toList(runningJobs.values());
        }
        for (Object element : jobs) {
            Job job = (Job) element;
            try {
                job.getClass();
                kotlinx.coroutines.Job$DefaultImpls.cancel$default(job, null, 1, null);
            } catch (Throwable ignored) {
                // The released body wraps each cancel in runCatching.
            }
        }
        runningJobs.clear();
        ThreadPoolExecutor executor = searchExecutor;
        if (executor != null) {
            executor.shutdownNow();
        }
        searchExecutor = null;
        ExecutorCoroutineDispatcher dispatcher = searchDispatcher;
        if (dispatcher != null) {
            dispatcher.close();
        }
        searchDispatcher = null;
    }

    public final void cancelNetwork() {
        try {
            OkGo.getInstance().cancelTag("detail_fallback_search");
        } catch (Throwable ignored) {
            // runCatching around the HTTP cancel
        }
        try {
            JsLoader.stopSearch();
        } catch (Throwable ignored) {
            // runCatching around the spider stop
        }
    }

    public void onCleared() {
        stopSearchRuntime();
        cancelNetwork();
        super.onCleared();
    }

    /** Runs up to six queued tasks of one batch token, stopping at the first refusal. */
    public final void startBatch(String token) {
        for (int started = 0; started < 6; started++) {
            if (!startNextTask(token)) {
                return;
            }
        }
    }

    public final void pauseSearch() {
        if (searchPaused) {
            return;
        }
        boolean empty = pendingKeys.isEmpty();
        stopSearchRuntime();
        cancelNetwork();
        if (empty) {
            return;
        }
        searchPaused = true;
        currentToken = "";
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                    null, null, null, 0, 0, 0, null, false, null, null, false, false, null, false,
                    0x7fffb, null);
            if (flow.compareAndSet(current, next)) {
                return;
            }
        }
    }

    /**
     * Runs a search for {@code keyword} (falling back to the state input), tagged with
     * {@code groupKey}.
     *
     * <p>A blank keyword is ignored.  The released body then clears the result ordering, cancels
     * the pending suggestion request, records the history entry and republishes the state with
     * both {@code input} and {@code keyword} set to the trimmed word and the single "all sources"
     * tab, before handing over to {@code beginSearch(word, groupKey)}.
     */
    public final void search(String keyword, String groupKey) {
        String source = keyword != null ? keyword : _state.getValue().getInput();
        String word = StringsKt__StringsKt.trim(source).toString();
        if (word.length() == 0) {
            return;
        }
        Job job = suggestJob;
        if (job != null) {
            kotlinx.coroutines.Job$DefaultImpls.cancel$default(job, null, 1, null);
        }
        HistoryHelper.setSearchHistory(word);
        resultOrder.clear();
        orderCounter.set(0);
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            Pair all = TuplesKt.to("__all__", "\u5168\u90e8");
            List tabs = CollectionsKt__CollectionsJVMKt.listOf(all);
            SearchUiState next = SearchUiState.copy$default(current, word, word, true, tabs, 0,
                    MapsKt__MapsKt.emptyMap(), CollectionsKt__CollectionsKt.emptyList(),
                    searchHistory(), 0, 0, 0, null, false, null,
                    CollectionsKt__CollectionsKt.emptyList(), false, false, null, false,
                    0x6bf00, null);
            if (flow.compareAndSet(current, next)) {
                beginSearch(word, groupKey);
                return;
            }
        }
    }

    // ---- B7h: the search main chain ------------------------------------------------
    // beginSearch fans one keyword out to every searchable source, runSource drives a single task
    // through fetchSourceItems and publishResult, and resumeSearch rebuilds the queue after a
    // pause.  The block launchers (loadTrending, onInput) and the three suspend entry points
    // (fetchSuggestions, fetchSourceItems, quickSearch) reuse the shipped continuation classes:
    // each one keeps the released spill slots, clears the high label bit when resumed and returns
    // the coroutine marker unchanged, exactly like the Kotlin state machine it replaces.

    /** Refreshes the trending boards through the shipped trending block. */
    public final void loadTrending(boolean force) {
        int cat = _state.getValue().getTrendingCat();
        Job job = trendingJob;
        if (job != null) {
            kotlinx.coroutines.Job$DefaultImpls.cancel$default(job, null, 1, null);
        }
        List groups = _state.getValue().getTrending().getGroups();
        boolean hasData = false;
        if (!groups.isEmpty()) {
            for (Object element : groups) {
                if (!((TrendingGroup) element).getItems().isEmpty()) {
                    hasData = true;
                    break;
                }
            }
        }
        trendingJob = BuildersKt.launch$default(ViewModelKt.getViewModelScope(this), null, null,
                new SearchViewModel$loadTrending$1(this, hasData, cat, force, null), 3, null);
    }

    /** Records the typed text, then either clears the suggestion list or asks for new ones. */
    public final void onInput(String text) {
        text.getClass();
        MutableStateFlow<SearchUiState> flow = _state;
        while (true) {
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, text, null, false, null, 0,
                    null, null, null, 0, 0, 0, null, false, null, null, false, false, null, false,
                    0x7fffe, null);
            if (flow.compareAndSet(current, next)) {
                break;
            }
        }
        if (StringsKt__StringsKt.isBlank(text)) {
            Job pending = suggestJob;
            if (pending != null) {
                kotlinx.coroutines.Job$DefaultImpls.cancel$default(pending, null, 1, null);
            }
            MutableStateFlow<SearchUiState> blank = _state;
            while (true) {
                SearchUiState current = blank.getValue();
                SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                        null, null, null, 0, 0, 0, null, false, null,
                        CollectionsKt__CollectionsKt.emptyList(), false, false, null, false,
                        0x63fff, null);
                if (blank.compareAndSet(current, next)) {
                    return;
                }
            }
        }
        Job previous = suggestJob;
        if (previous != null) {
            kotlinx.coroutines.Job$DefaultImpls.cancel$default(previous, null, 1, null);
        }
        suggestJob = BuildersKt.launch$default(ViewModelKt.getViewModelScope(this), null, null,
                new SearchViewModel$onInput$3(this, text, null), 3, null);
    }

    /**
     * Collects the iQiyi and Tencent suggestions for {@code keyword}.
     *
     * <p>The released body flips the two suggestion flags, runs the two source requests inside one
     * coroutine scope that merges them into a set, and republishes the first fifteen entries with
     * the loading flag cleared.
     */
    public final Object fetchSuggestions(String keyword, Continuation completion) {
        SearchViewModel$fetchSuggestions$1 cont;
        if (completion instanceof SearchViewModel$fetchSuggestions$1
                && ((((SearchViewModel$fetchSuggestions$1) completion).label & 0x80000000) != 0)) {
            cont = (SearchViewModel$fetchSuggestions$1) completion;
            cont.label -= 0x80000000;
        } else {
            cont = new SearchViewModel$fetchSuggestions$1(this, completion);
        }
        Object resumed = cont.result;
        Object suspended = kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt
                .getCOROUTINE_SUSPENDED();
        LinkedHashSet merged;
        if (cont.label != 0) {
            if (cont.label != 1) {
                okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf
                        .m("call to 'resume' before 'invoke' with coroutine");
                return null;
            }
            merged = (LinkedHashSet) cont.L$1;
            kotlin.ResultKt.throwOnFailure(resumed);
        } else {
            kotlin.ResultKt.throwOnFailure(resumed);
            MutableStateFlow<SearchUiState> loading = _state;
            while (true) {
                SearchUiState current = loading.getValue();
                SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                        null, null, null, 0, 0, 0, null, false, null, null, true, true, null, false,
                        0x67fff, null);
                if (loading.compareAndSet(current, next)) {
                    break;
                }
            }
            merged = new LinkedHashSet();
            SearchViewModel$fetchSuggestions$3 block =
                    new SearchViewModel$fetchSuggestions$3(merged, this, keyword, null);
            cont.L$0 = null;
            cont.L$1 = merged;
            cont.label = 1;
            Object scoped = kotlinx.coroutines.CoroutineScopeKt.coroutineScope(block, cont);
            if (scoped == suspended) {
                return suspended;
            }
        }
        MutableStateFlow<SearchUiState> result = _state;
        while (true) {
            SearchUiState current = result.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                    null, null, null, 0, 0, 0, null, false, null,
                    CollectionsKt___CollectionsKt.take(merged, 15), false, false, null, false,
                    0x73fff, null);
            if (result.compareAndSet(current, next)) {
                return kotlin.Unit.INSTANCE;
            }
        }
    }

    /**
     * Runs one source search and maps its videos onto the shipped result items.
     *
     * <p>Requests run on the search dispatcher when the runtime is up and on the IO dispatcher
     * otherwise. Blank or missing video identifiers are dropped, duplicates collapse on the
     * identifier, and a cancellation escapes while any other failure yields no items.
     */
    public final Object fetchSourceItems(String sourceKey, String word, String token,
            Continuation completion) {
        SearchViewModel$fetchSourceItems$1 cont;
        if (completion instanceof SearchViewModel$fetchSourceItems$1
                && ((((SearchViewModel$fetchSourceItems$1) completion).label & 0x80000000) != 0)) {
            cont = (SearchViewModel$fetchSourceItems$1) completion;
            cont.label -= 0x80000000;
        } else {
            cont = new SearchViewModel$fetchSourceItems$1(this, completion);
        }
        Object resumed = cont.result;
        Object suspended = kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt
                .getCOROUTINE_SUSPENDED();
        String key;
        Object fetched;
        if (cont.label != 0) {
            if (cont.label != 1) {
                okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf
                        .m("call to 'resume' before 'invoke' with coroutine");
                return null;
            }
            key = (String) cont.L$0;
            fetched = resumed;
        } else {
            key = sourceKey;
            fetched = null;
        }
        try {
            if (cont.label == 0) {
                kotlin.ResultKt.throwOnFailure(resumed);
                com.github.tvbox.osc.viewmodel.SourceViewModel source =
                        new com.github.tvbox.osc.viewmodel.SourceViewModel();
                kotlinx.coroutines.CoroutineDispatcher crawler = searchDispatcher != null
                        ? searchDispatcher
                        : Dispatchers.getIO();
                androidx.lifecycle.MutableLiveData live = source.detailFallbackSearchResult;
                live.getClass();
                SearchViewModel$fetchSourceItems$xml$1 block =
                        new SearchViewModel$fetchSourceItems$xml$1(crawler, source, key, word, token,
                                null);
                cont.L$0 = key;
                cont.L$1 = null;
                cont.L$2 = null;
                cont.L$3 = null;
                cont.L$4 = null;
                cont.label = 1;
                Object observed = request(live, block, cont);
                if (observed == suspended) {
                    return suspended;
                }
                fetched = observed;
            } else {
                kotlin.ResultKt.throwOnFailure(resumed);
            }
            com.github.tvbox.osc.bean.AbsXml xml = (com.github.tvbox.osc.bean.AbsXml) fetched;
            List videos;
            if (xml != null && xml.movie != null) {
                videos = xml.movie.videoList;
            } else {
                videos = null;
            }
            if (videos == null) {
                videos = CollectionsKt__CollectionsKt.emptyList();
            }
            ArrayList candidates = new ArrayList();
            for (Object element : videos) {
                com.github.tvbox.osc.bean.Movie$Video video =
                        (com.github.tvbox.osc.bean.Movie$Video) element;
                String id = video.id;
                if (id == null) {
                    continue;
                }
                if (StringsKt__StringsKt.isBlank(id)) {
                    continue;
                }
                candidates.add(video);
            }
            HashSet seen = new HashSet();
            ArrayList distinct = new ArrayList();
            for (int index = 0; index < candidates.size(); index++) {
                com.github.tvbox.osc.bean.Movie$Video video =
                        (com.github.tvbox.osc.bean.Movie$Video) candidates.get(index);
                if (seen.add(video.id)) {
                    distinct.add(video);
                }
            }
            ArrayList items = new ArrayList(
                    CollectionsKt__IterablesKt.collectionSizeOrDefault(distinct, 10));
            for (Object element : distinct) {
                com.github.tvbox.osc.bean.Movie$Video video =
                        (com.github.tvbox.osc.bean.Movie$Video) element;
                items.add(new VodItem(video.id == null ? "" : video.id,
                        video.name == null ? "" : video.name,
                        video.pic == null ? "" : video.pic,
                        video.note == null ? "" : video.note,
                        video.year,
                        video.type == null ? "" : video.type,
                        video.area == null ? "" : video.area,
                        key,
                        video.tag == null ? "" : video.tag,
                        "",
                        video.action,
                        null));
            }
            return items;
        } catch (java.util.concurrent.CancellationException cancelled) {
            throw cancelled;
        } catch (Exception failure) {
            return CollectionsKt__CollectionsKt.emptyList();
        }
    }

    /**
     * Runs one keyword through the fallback crawler and maps its videos onto result items.

     *
     * <p>Blank keywords or group keys yield nothing. The released body searches the detail
     * fallback cell without the search dispatcher, drops blank identifiers, collapses duplicates
     * and keeps a cancellation while swallowing any other failure.
     */
    public final Object quickSearch(String word, String groupKey, Continuation completion) {
        SearchViewModel$quickSearch$1 cont;
        if (completion instanceof SearchViewModel$quickSearch$1
                && ((((SearchViewModel$quickSearch$1) completion).label & 0x80000000) != 0)) {
            cont = (SearchViewModel$quickSearch$1) completion;
            cont.label -= 0x80000000;
        } else {
            cont = new SearchViewModel$quickSearch$1(this, completion);
        }
        Object resumed = cont.result;
        Object suspended = kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt
                .getCOROUTINE_SUSPENDED();
        try {
            String key;
            Object fetched;
            if (cont.label != 0) {
                if (cont.label != 1) {
                    okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf
                            .m("call to 'resume' before 'invoke' with coroutine");
                    return null;
                }
                key = (String) cont.L$1;
                kotlin.ResultKt.throwOnFailure(resumed);
                fetched = resumed;
            } else {
                kotlin.ResultKt.throwOnFailure(resumed);
                if (StringsKt__StringsKt.isBlank(word)) {
                    return CollectionsKt__CollectionsKt.emptyList();
                }
                if (StringsKt__StringsKt.isBlank(groupKey)) {
                    return CollectionsKt__CollectionsKt.emptyList();
                }
                key = groupKey;
                com.github.tvbox.osc.viewmodel.SourceViewModel source =
                        new com.github.tvbox.osc.viewmodel.SourceViewModel();
                androidx.lifecycle.MutableLiveData live = source.detailFallbackSearchResult;
                live.getClass();
                SearchViewModel$quickSearch$xml$1 block =
                        new SearchViewModel$quickSearch$xml$1(source, key, word, null);
                cont.L$0 = null;
                cont.L$1 = key;
                cont.L$2 = null;
                cont.label = 1;
                Object observed = request(live, block, cont);
                if (observed == suspended) {
                    return suspended;
                }
                fetched = observed;
            }
            com.github.tvbox.osc.bean.AbsXml xml = (com.github.tvbox.osc.bean.AbsXml) fetched;
            List videos;
            if (xml != null && xml.movie != null) {
                videos = xml.movie.videoList;
            } else {
                videos = null;
            }
            if (videos == null) {
                videos = CollectionsKt__CollectionsKt.emptyList();
            }
            ArrayList candidates = new ArrayList();
            for (Object element : videos) {
                com.github.tvbox.osc.bean.Movie$Video video =
                        (com.github.tvbox.osc.bean.Movie$Video) element;
                String id = video.id;
                if (id == null) {
                    continue;
                }
                if (StringsKt__StringsKt.isBlank(id)) {
                    continue;
                }
                candidates.add(video);
            }
            HashSet seen = new HashSet();
            ArrayList distinct = new ArrayList();
            for (int index = 0; index < candidates.size(); index++) {
                com.github.tvbox.osc.bean.Movie$Video video =
                        (com.github.tvbox.osc.bean.Movie$Video) candidates.get(index);
                if (seen.add(video.id)) {
                    distinct.add(video);
                }
            }
            ArrayList items = new ArrayList(
                    CollectionsKt__IterablesKt.collectionSizeOrDefault(distinct, 10));
            for (Object element : distinct) {
                com.github.tvbox.osc.bean.Movie$Video video =
                        (com.github.tvbox.osc.bean.Movie$Video) element;
                items.add(new VodItem(video.id == null ? "" : video.id,
                        video.name == null ? "" : video.name,
                        video.pic == null ? "" : video.pic,
                        video.note == null ? "" : video.note,
                        video.year,
                        video.type == null ? "" : video.type,
                        video.area == null ? "" : video.area,
                        key,
                        video.tag == null ? "" : video.tag,
                        "",
                        video.action,
                        null));
            }
            return items;
        } catch (java.util.concurrent.CancellationException cancelled) {
            throw cancelled;
        } catch (Exception failure) {
            return CollectionsKt__CollectionsKt.emptyList();
        }
    }

    /**
     * Books one finished source search: the item list is published, the task leaves the running
     * sets and the queue advances, unless the token moved on or the task was already marked.
     */
    public final Object runSource(SearchViewModel$SearchTask task, Continuation completion) {
        SearchViewModel$runSource$1 cont;
        if (completion instanceof SearchViewModel$runSource$1
                && ((((SearchViewModel$runSource$1) completion).label & 0x80000000) != 0)) {
            cont = (SearchViewModel$runSource$1) completion;
            cont.label -= 0x80000000;
        } else {
            cont = new SearchViewModel$runSource$1(this, completion);
        }
        Object resumed = cont.result;
        Object suspended = kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt
                .getCOROUTINE_SUSPENDED();
        List items;
        if (cont.label != 0) {
            if (cont.label != 1) {
                okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf
                        .m("call to 'resume' before 'invoke' with coroutine");
                return null;
            }
            task = (SearchViewModel$SearchTask) cont.L$0;
            kotlin.ResultKt.throwOnFailure(resumed);
            items = (List) resumed;
        } else {
            kotlin.ResultKt.throwOnFailure(resumed);
            if (!Intrinsics.areEqual(task.getToken(), currentToken)) {
                return kotlin.Unit.INSTANCE;
            }
            if (!pendingKeys.contains(task.getSourceKey())) {
                return kotlin.Unit.INSTANCE;
            }
            cont.L$0 = task;
            cont.label = 1;
            Object fetched = fetchSourceItems(task.getSourceKey(), task.getWord(), task.getToken(),
                    cont);
            if (fetched == suspended) {
                return suspended;
            }
            items = (List) fetched;
        }
        if (!Intrinsics.areEqual(task.getToken(), currentToken)) {
            return kotlin.Unit.INSTANCE;
        }
        if (!markFinished(task.getSourceKey(), task.getToken())) {
            return kotlin.Unit.INSTANCE;
        }
        runningJobs.remove(task.getSourceKey());
        startedTasks.remove(task);
        publishResult(task, items);
        startNextTask(task.getToken());
        finishIfDone(task.getToken());
        return kotlin.Unit.INSTANCE;
    }

    /**
     * Restarts the queue after a pause: the pending keys are rebuilt into tasks for the current
     * keyword under a fresh token, or the searching flag is cleared when nothing is pending.
     */
    public final void resumeSearch() {
        if (!searchPaused) {
            return;
        }
        searchPaused = false;
        List keys;
        synchronized (pendingKeys) {
            keys = CollectionsKt___CollectionsKt.toList(pendingKeys);
        }
        if (keys.isEmpty()) {
            MutableStateFlow<SearchUiState> idle = _state;
            while (true) {
                SearchUiState current = idle.getValue();
                SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                        null, null, null, 0, 0, 0, null, false, null, null, false, false, null, false,
                        0x7fffb, null);
                if (idle.compareAndSet(current, next)) {
                    return;
                }
            }
        }
        String token = nextToken();
        startedKeys.clear();
        releasedKeys.clear();
        startedTasks.clear();
        String keyword = _state.getValue().getKeyword();
        synchronized (waitingTasks) {
            waitingTasks.clear();
            for (Object element : keys) {
                String key = (String) element;
                key.getClass();
                SourceSearchEntry entry = _state.getValue().entryOf(key);
                String name = entry != null ? entry.getName() : null;
                if (name == null) {
                    name = "";
                }
                waitingTasks.add(new SearchViewModel$SearchTask(key, name, keyword, token));
            }
        }
        MutableStateFlow<SearchUiState> busy = _state;
        while (true) {
            SearchUiState current = busy.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, true, null, 0,
                    null, null, null, 0, 0, 0, null, false, null, null, false, false, null, false,
                    0x7fffb, null);
            if (busy.compareAndSet(current, next)) {
                break;
            }
        }
        ensureSearchRuntime();
        startBatch(token);
    }

    /**
     * Fans one keyword out to the searchable sources and starts the batch.
     *
     * <p>The source list comes from the visibility seam, falls back to an empty list when it
     * throws, and is then narrowed by the requested group key, the only-default flag or the block
     * list (with the home source first). No source means the searching flag is cleared; otherwise
     * the result map is replaced, the pending keys are booked and the first six tasks start.
     */
    public final void beginSearch(String keyword, String groupKey) {
        stopSearchRuntime();
        cancelNetwork();
        synchronized (waitingTasks) {
            waitingTasks.clear();
        }
        pendingKeys.clear();
        startedKeys.clear();
        releasedKeys.clear();
        runningJobs.clear();
        startedTasks.clear();
        searchPaused = false;
        List visible;
        try {
            visible = SourceVisibilityKt.visibleSources(ApiConfig.get().getSourceBeanList());
        } catch (Throwable failure) {
            visible = CollectionsKt__CollectionsKt.emptyList();
        }
        ArrayList searchable = new ArrayList();
        for (Object element : visible) {
            SourceBean bean = (SourceBean) element;
            if (bean.isSearchable()) {
                searchable.add(bean);
            }
        }
        SearchUiState snapshot = _state.getValue();
        List chosen;
        if (groupKey != null) {
            ArrayList matched = new ArrayList();
            for (int index = 0; index < searchable.size(); index++) {
                SourceBean bean = (SourceBean) searchable.get(index);
                if (Intrinsics.areEqual(bean.getKey(), groupKey)) {
                    matched.add(bean);
                }
            }
            chosen = matched;
        } else if (snapshot.getOnlyDefaultSource()) {
            SourceBean home = ApiConfig.get().getHomeSourceBean();
            ArrayList matched = new ArrayList();
            for (int index = 0; index < searchable.size(); index++) {
                SourceBean bean = (SourceBean) searchable.get(index);
                if (home == null) {
                    continue;
                }
                if (Intrinsics.areEqual(bean.getKey(), home.getKey())) {
                    matched.add(bean);
                }
            }
            chosen = matched;
        } else {
            SourceBean home = ApiConfig.get().getHomeSourceBean();
            String homeKey = home != null ? home.getKey() : null;
            ArrayList allowed = new ArrayList();
            for (int index = 0; index < searchable.size(); index++) {
                SourceBean bean = (SourceBean) searchable.get(index);
                if (!snapshot.getBlockedSources().contains(bean.getKey())) {
                    allowed.add(bean);
                }
            }
            chosen = CollectionsKt___CollectionsKt.sortedWith(allowed,
                    new SearchViewModel$beginSearch$$inlined$sortedByDescending$1(homeKey));
        }
        if (chosen.isEmpty()) {
            MutableStateFlow<SearchUiState> idle = _state;
            while (true) {
                SearchUiState current = idle.getValue();
                SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                        null, null, null, 0, 0, 0, null, false, null, null, false, false, null, false,
                        0x7fffb, null);
                if (idle.compareAndSet(current, next)) {
                    return;
                }
            }
        }
        String token;
        ArrayList tasks;
        while (true) {
            LinkedHashMap entries = new LinkedHashMap(
                    kotlin.ranges.RangesKt___RangesKt.coerceAtLeast(
                            MapsKt__MapsJVMKt.mapCapacity(
                                    CollectionsKt__IterablesKt.collectionSizeOrDefault(chosen, 10)),
                            16));
            for (Object element : chosen) {
                SourceBean bean = (SourceBean) element;
                bean.getKey().getClass();
                bean.getName().getClass();
                entries.put(bean.getKey(), new SourceSearchEntry(bean.getKey(), bean.getName(),
                        true, CollectionsKt__CollectionsKt.emptyList()));
            }
            MutableStateFlow<SearchUiState> flow = _state;
            SearchUiState current = flow.getValue();
            SearchUiState next = SearchUiState.copy$default(current, null, null, false, null, 0,
                    entries, null, null, 0, 0, 0, null, false, null, null, false, false, null, false,
                    0x7ffdf, null);
            if (flow.compareAndSet(current, next)) {
                token = nextToken();
                tasks = new ArrayList(
                        CollectionsKt__IterablesKt.collectionSizeOrDefault(chosen, 10));
                for (Object element : chosen) {
                    SourceBean bean = (SourceBean) element;
                    bean.getKey().getClass();
                    bean.getName().getClass();
                    tasks.add(new SearchViewModel$SearchTask(bean.getKey(), bean.getName(),
                            keyword, token));
                }
                break;
            }
        }
        ArrayList keys = new ArrayList(
                CollectionsKt__IterablesKt.collectionSizeOrDefault(tasks, 10));
        for (Object element : tasks) {
            keys.add(((SearchViewModel$SearchTask) element).getSourceKey());
        }
        ((Set) pendingKeys).addAll(keys);
        synchronized (waitingTasks) {
            waitingTasks.addAll(tasks);
        }
        ensureSearchRuntime();
        startBatch(token);
    }

    /** Replaces the retired advance runnable. */
    private static final class AdvanceRunnable implements Runnable {
        private final SearchViewModel model;
        private final SearchViewModel$SearchTask task;

        AdvanceRunnable(SearchViewModel model, SearchViewModel$SearchTask task) {
            this.model = model;
            this.task = task;
        }

        @Override
        public void run() {
            scheduleAdvance$lambda$0$0(model, task);
        }
    }

    /** Replaces the retired timeout runnable. */
    private static final class TimeoutRunnable implements Runnable {
        private final SearchViewModel model;
        private final SearchViewModel$SearchTask task;

        TimeoutRunnable(SearchViewModel model, SearchViewModel$SearchTask task) {
            this.model = model;
            this.task = task;
        }

        @Override
        public void run() {
            scheduleTimeout$lambda$0$0(model, task);
        }
    }

    /** Replaces the retired main-handler runnable the timeout body posts. */
    private static final class TimeoutDispatch implements Runnable {
        private final SearchViewModel model;
        private final SearchViewModel$SearchTask task;

        TimeoutDispatch(SearchViewModel model, SearchViewModel$SearchTask task) {
            this.model = model;
            this.task = task;
        }

        @Override
        public void run() {
            scheduleTimeout$lambda$0$0$0(model, task);
        }
    }
}
