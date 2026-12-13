package com.github.tvbox.osc.mobile.data;

import androidx.lifecycle.ViewModel;
import androidx.lifecycle.ViewModelKt;
import com.github.tvbox.osc.util.HistoryHelper;
import com.orhanobut.hawk.Hawk;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.atomic.AtomicInteger;
import kotlin.Pair;
import kotlin.TuplesKt;
import kotlin.collections.CollectionsKt___CollectionsKt;
import kotlin.collections.CollectionsKt__CollectionsJVMKt;
import kotlin.collections.CollectionsKt__CollectionsKt;
import kotlin.collections.CollectionsKt__MutableCollectionsKt;
import kotlin.collections.MapsKt__MapsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.text.StringsKt__StringsKt;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.Job;
import kotlinx.coroutines.flow.MutableStateFlow;

/**
 * Editable source for the UI search scheduler seam (S1-5) and the search history seam (S1-6b).
 *
 * <p>Only the nine migrated methods carry production implementations. Every other member is a
 * compile-only declaration whose body is discarded by {@code patch_ui13.stage_search_view}; the
 * field and method signatures exist so javac checks the emitted ABI against the released class.
 */
public final class SearchViewModel extends ViewModel {

    private static int SEARCH_MAX_THREADS = Integer.parseInt("0");

    private volatile String currentToken = "";
    private final Set<String> pendingKeys = new java.util.HashSet<String>();
    private final List<SearchViewModel$SearchTask> waitingTasks = new java.util.ArrayList<SearchViewModel$SearchTask>();
    private final Set<String> startedKeys = new java.util.HashSet<String>();
    private final Set<SearchViewModel$SearchTask> startedTasks = new java.util.HashSet<SearchViewModel$SearchTask>();
    private final Map<String, Job> runningJobs = new java.util.HashMap<String, Job>();
    private ScheduledExecutorService searchScheduler;
    private final MutableStateFlow<SearchUiState> _state = null;
    private Job suggestJob;
    private final HashMap resultOrder = null;
    private final AtomicInteger orderCounter = null;

    private SearchViewModel() {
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

    public final void scheduleAdvance(SearchViewModel$SearchTask task) {
        throw new AssertionError("compile-only");
    }

    public final void scheduleTimeout(SearchViewModel$SearchTask task) {
        throw new AssertionError("compile-only");
    }

    public final void stopScheduler() {
        throw new AssertionError("compile-only");
    }

    public final void cancelNetwork() {
        throw new AssertionError("compile-only");
    }
}
