package com.github.tvbox.osc.mobile.data;

import android.app.Activity;
import android.util.Log;
import androidx.lifecycle.ViewModelKt;
import androidx.lifecycle.ViewModel;
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.mobile.node.NodeJsSpiderService;
import com.github.tvbox.osc.mobile.node.NodeJsApiStore;
import com.github.tvbox.osc.mobile.node.NodePhase;
import com.github.tvbox.osc.mobile.node.NodeServiceState;
import com.github.tvbox.osc.util.HistoryHelper;
import com.orhanobut.hawk.Hawk;
import java.util.ArrayList;
import java.util.concurrent.CancellationException;
import kotlin.collections.CollectionsKt__CollectionsKt;
import kotlin.collections.CollectionsKt___CollectionsKt;
import java.util.List;
import kotlin.ResultKt;
import kotlin.TuplesKt;
import kotlin.Unit;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt;
import kotlin.coroutines.jvm.internal.DebugProbesKt;
import kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsJvmKt;
import kotlin.jvm.internal.Ref;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.CancellableContinuationImpl;
import kotlinx.coroutines.Dispatchers;
import com.github.tvbox.osc.mobile.data.live.LiveConfigStore;
import kotlinx.coroutines.flow.FlowKt;
import kotlinx.coroutines.flow.MutableStateFlow;
import kotlinx.coroutines.flow.StateFlow;
import kotlinx.coroutines.flow.StateFlowKt;
import kotlinx.coroutines.sync.Mutex;
import kotlinx.coroutines.sync.MutexKt;

/**
 * Editable source for the source-configuration view model (phase B B9a).
 *
 * <p>Only the six migrated methods carry production implementations.  Every other member is a
 * compile-only declaration whose body is discarded by {@code s1_ui20.stage_api_config_view}; the
 * field and method signatures exist so javac checks the emitted ABI against the released class.
 */
public final class ApiConfigViewModel extends ViewModel {

    private static final Mutex activationMutex;

    public static final ApiConfigViewModel$Companion Companion;

    public static final int $stable;

    private final MutableStateFlow _lines;

    private final StateFlow lines;

    private final MutableStateFlow _activeUrl;

    private final StateFlow activeUrl;

    private final MutableStateFlow _status;

    private final StateFlow status;

    // ---- B9a: class initialisation and construction ---------------------------------
    // The class initializer builds the companion and one shared activation mutex; the
    // constructor publishes the three state cells (empty list, empty url, idle status) and then
    // refreshes them from the persisted configuration.

    static {
        Companion = new ApiConfigViewModel$Companion(null);
        $stable = 8;
        activationMutex = MutexKt.Mutex$default(false, 1, null);
    }

    public ApiConfigViewModel() {
        super();
        MutableStateFlow linesFlow =
                StateFlowKt.MutableStateFlow(CollectionsKt__CollectionsKt.emptyList());
        this._lines = linesFlow;
        this.lines = FlowKt.asStateFlow(linesFlow);
        MutableStateFlow activeFlow = StateFlowKt.MutableStateFlow("");
        this._activeUrl = activeFlow;
        this.activeUrl = FlowKt.asStateFlow(activeFlow);
        MutableStateFlow statusFlow = StateFlowKt.MutableStateFlow(ApiStatus$Idle.INSTANCE);
        this._status = statusFlow;
        this.status = FlowKt.asStateFlow(statusFlow);
        refresh();
    }

    public final StateFlow getLines() {
        return lines;
    }

    public final StateFlow getActiveUrl() {
        return activeUrl;
    }

    public final StateFlow getStatus() {
        return status;
    }

    /** Returns the status cell to its idle instance. */
    public final void clearStatus() {
        _status.setValue(ApiStatus$Idle.INSTANCE);
    }

    // ---- B9b1: refresh, reordering and the home memory --------------------------------
    // `refresh` republishes the persisted active url and rebuilds the source rows from the
    // persisted line strings; `move` and `ensureCustomSourceLine` only hand a synthetic updater
    // to the shipped line store, which performs the write and refreshes again.

    public final void refresh() {
        MutableStateFlow active = this._activeUrl;
        Object url = Hawk.get("api_url", "");
        url.getClass();
        active.setValue(url);
        MutableStateFlow linesFlow = this._lines;
        List stored = readLines();
        List rebuilt = new ArrayList();
        for (Object element : stored) {
            String raw = (String) element;
            String name = HistoryHelper.getApiLineName(raw);
            name.getClass();
            String address = HistoryHelper.getApiLineUrl(raw);
            address.getClass();
            rebuilt.add(new ApiLine(name, address, raw));
        }
        linesFlow.setValue(rebuilt);
    }

    public final void move(int from, int to) {
        List current = (List) this._lines.getValue();
        if (from >= 0 && from < current.size() && to >= 0 && to < current.size()) {
            if (from == to) {
                return;
            }
            writeLines(new $$ExternalSynthetic$kp$fd8bc7ed9f416655406075cbb97b43be(from, to));
        }
    }

    public final void ensureCustomSourceLine(boolean replace) {
        LocalScriptSourceStore store = LocalScriptSourceStore.INSTANCE;
        String aggregate = store.aggregateApi();
        String name = store.configName();
        String line = HistoryHelper.buildApiLine(name, aggregate);
        writeLines(new $$ExternalSynthetic$kp$00bbdb21173f2d6772437880b329e102(replace, line,
                aggregate));
    }

    public final void rememberHome(String apiUrl) {
        if (apiUrl.length() > 0) {
            String key = "api_home_" + NodeJsApiStore.INSTANCE.md5(apiUrl);
            Hawk.put(key, Hawk.get("home_api", ""));
        }
    }

    public final void restoreHome(String apiUrl) {
        String key = "api_home_" + NodeJsApiStore.INSTANCE.md5(apiUrl);
        Hawk.put("home_api", Hawk.get(key, ""));
    }

    // ---- B9b2: custom source CRUD and the node cache ---------------------------------
    // Every member here only wires the view-model scope and a shipped continuation; the work
    // itself (store writes, dialogs, callbacks) stays in the released `invokeSuspend` bodies.

    public final void addCustomHttpSource(Activity activity, String name, String url, String type,
            int siteType, String ext, String apiUrl, Function1 callback) {
        activity.getClass();
        name.getClass();
        url.getClass();
        type.getClass();
        callback.getClass();
        CoroutineScope scope = ViewModelKt.getViewModelScope(this);
        BuildersKt.launch$default(scope, null, null,
                new ApiConfigViewModel$addCustomHttpSource$2(callback, this, activity, name, url,
                        type, siteType, ext, apiUrl, null), 3, null);
    }

    public final void updateCustomSource(Activity activity, LocalScriptSourceStore$Record record,
            Function1 callback) {
        activity.getClass();
        record.getClass();
        callback.getClass();
        CoroutineScope scope = ViewModelKt.getViewModelScope(this);
        BuildersKt.launch$default(scope, null, null,
                new ApiConfigViewModel$updateCustomSource$2(callback, this, activity, record,
                        null), 3, null);
    }

    public final void deleteCustomSource(Activity activity, String key, Function1 callback) {
        activity.getClass();
        key.getClass();
        callback.getClass();
        CoroutineScope scope = ViewModelKt.getViewModelScope(this);
        BuildersKt.launch$default(scope, null, null,
                new ApiConfigViewModel$deleteCustomSource$2(callback, this, activity, key, null),
                3, null);
    }

    public final void importLocalScripts(Activity activity, List uris, Function1 callback) {
        activity.getClass();
        uris.getClass();
        callback.getClass();
        CoroutineScope scope = ViewModelKt.getViewModelScope(this);
        BuildersKt.launch$default(scope, null, null,
                new ApiConfigViewModel$importLocalScripts$2(callback, this, activity, uris, null),
                3, null);
    }

    public final void syncLocalScriptSources(Activity activity, boolean prune,
            boolean dropMissing, Function1 callback) {
        activity.getClass();
        callback.getClass();
        CoroutineScope scope = ViewModelKt.getViewModelScope(this);
        BuildersKt.launch$default(scope, null, null,
                new ApiConfigViewModel$syncLocalScriptSources$2(callback, this, dropMissing, prune,
                        activity, null), 3, null);
    }

    public final void removeCustomSources(Activity activity, Function0 callback) {
        activity.getClass();
        callback.getClass();
        CoroutineScope scope = ViewModelKt.getViewModelScope(this);
        BuildersKt.launch$default(scope, null, null,
                new ApiConfigViewModel$removeCustomSources$2(this, callback, activity, null), 3,
                null);
    }

    public final void reorderCustomSources(List keys, Function1 callback) {
        keys.getClass();
        callback.getClass();
        CoroutineScope scope = ViewModelKt.getViewModelScope(this);
        BuildersKt.launch$default(scope, null, null,
                new ApiConfigViewModel$reorderCustomSources$2(this, keys, callback, null), 3,
                null);
    }

    public final void clearNodeCache(ApiLine line, Activity activity, Function1 callback,
            Function0 done) {
        line.getClass();
        activity.getClass();
        callback.getClass();
        done.getClass();
        if (!line.isNode()) {
            return;
        }
        CoroutineScope scope = ViewModelKt.getViewModelScope(this);
        BuildersKt.launch$default(scope, null, null,
                new ApiConfigViewModel$clearNodeCache$1(activity, line, done, callback, null), 3,
                null);
    }

    // ---- B9b3a: activation entry points -----------------------------------------------
    // `activate` only launches the shipped activation body; `apply` and `save` decide whether to
    // activate at all; `remove` rewrites the persisted rows first and then either resets the
    // active source, activates its successor or tells the node runtime that a line went away.

    public final void activate(Activity activity, String apiUrl, Function0 callback) {
        CoroutineScope scope = ViewModelKt.getViewModelScope(this);
        BuildersKt.launch$default(scope, null, null,
                new ApiConfigViewModel$activate$1(this, apiUrl, activity, callback, null), 3,
                null);
    }

    public final void apply(ApiLine line, Activity activity, boolean force, Function0 callback) {
        line.getClass();
        activity.getClass();
        callback.getClass();
        if (LocalScriptSourceStore.INSTANCE.isAggregate(line.getUrl())) {
            CoroutineScope scope = ViewModelKt.getViewModelScope(this);
            BuildersKt.launch$default(scope, null, null,
                    new ApiConfigViewModel$apply$1(this, line, callback, activity, null), 3,
                    null);
            return;
        }
        if (Intrinsics.areEqual(line.getUrl(), this._activeUrl.getValue()) && !force) {
            // The service state is only read for a node line, exactly as the shipped guard does.
            if (line.isNode() && ((NodeServiceState) NodeJsSpiderService.INSTANCE.getState()
                    .getValue()).getPhase() != NodePhase.Ready) {
                activate(activity, line.getUrl(), callback);
                return;
            }
            callback.invoke();
            return;
        }
        activate(activity, line.getUrl(), callback);
    }

    public final void save(ApiLine line, String name, String apiUrl, Activity activity,
            Function0 callback) {
        name.getClass();
        apiUrl.getClass();
        activity.getClass();
        callback.getClass();
        boolean active = line != null
                && Intrinsics.areEqual(line.getUrl(), this._activeUrl.getValue());
        if (line != null && !Intrinsics.areEqual(line.getUrl(), apiUrl) && line.isNode()) {
            NodeJsApiStore store = NodeJsApiStore.INSTANCE;
            if (store.isNodeUrl(apiUrl)) {
                store.setCacheDurationMinutes(apiUrl, store.cacheDurationMinutes(line.getUrl()));
            }
        }
        writeLines(new $$ExternalSynthetic$kp$22cacab9c1ee412003a1cb04dcf24912(name, apiUrl,
                line));
        if (line == null || active) {
            activate(activity, apiUrl, callback);
            return;
        }
        callback.invoke();
    }

    public final void remove(ApiLine line, Activity activity, Function0 callback) {
        line.getClass();
        activity.getClass();
        callback.getClass();
        List remaining = new ArrayList();
        writeLines(new $$ExternalSynthetic$kp$7618d85c7481e1edf834733ab1246484(line, remaining));
        if (Intrinsics.areEqual(line.getUrl(), this._activeUrl.getValue())) {
            String next = (String) CollectionsKt___CollectionsKt.firstOrNull(remaining);
            if (next == null) {
                Hawk.put("api_url", "");
                NodeJsApiStore.INSTANCE.clearActive();
                ApiConfig.get().clearNodeSites();
                CoroutineScope scope = ViewModelKt.getViewModelScope(this);
                BuildersKt.launch$default(scope, null, null,
                        new ApiConfigViewModel$remove$2(this, callback, null), 3, null);
                return;
            }
            String apiUrl = HistoryHelper.getApiLineUrl(next);
            apiUrl.getClass();
            activate(activity, apiUrl, callback);
            return;
        }
        if (line.isNode()) {
            CoroutineScope scope = ViewModelKt.getViewModelScope(this);
            BuildersKt.launch$default(scope, null, null,
                    new ApiConfigViewModel$remove$3(activity, line, null), 3, null);
        }
    }

    // ---- B9b3b: node activation and teardown -----------------------------------------
    // `activateNodeJs` is the state machine the launched activation body resumes through: it marks
    // the api active, fetches and merges the node sites, adopts the preferred source and reports
    // the outcome as an (ok, message) pair; `deactivateNode` only hops to the IO dispatcher.

    public final Object activateNodeJs(Activity activity, String apiUrl, Continuation completion) {
        ApiConfigViewModel$activateNodeJs$1 cont;
        if (completion instanceof ApiConfigViewModel$activateNodeJs$1
                && ((((ApiConfigViewModel$activateNodeJs$1) completion).label & 0x80000000) != 0)) {
            cont = (ApiConfigViewModel$activateNodeJs$1) completion;
            cont.label -= 0x80000000;
        } else {
            cont = new ApiConfigViewModel$activateNodeJs$1(this, completion);
        }
        Object resumed = cont.result;
        Object suspended = IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        int label = cont.label;
        Activity current = activity;
        String currentApi = apiUrl;
        if (label != 0) {
            if (label != 1) {
                okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m(
                        "call to 'resume' before 'invoke' with coroutine");
                return null;
            }
            current = (Activity) cont.L$0;
            currentApi = (String) cont.L$1;
        } else {
            ResultKt.throwOnFailure(resumed);
        }
        try {
            if (label != 0) {
                ResultKt.throwOnFailure(resumed);
            } else {
                NodeJsApiStore.INSTANCE.setActive(currentApi);
                cont.L$0 = current;
                cont.L$1 = currentApi;
                cont.label = 1;
                Object merged = NodeJsSpiderService.fetchAndMergeSites$default(
                        NodeJsSpiderService.INSTANCE, current, false, cont, 2, null);
                if (merged == suspended) {
                    return suspended;
                }
                resumed = merged;
            }
            ((Number) resumed).intValue();
            SourceBean preferred = NodeJsApiStore.INSTANCE.preferredSource();
            if (preferred != null) {
                ApiConfig.get().setSourceBean(preferred);
            }
            return TuplesKt.to(Boolean.TRUE, "");
        } catch (CancellationException error) {
            throw error;
        } catch (Exception error) {
            Log.w("ApiConfigVM", "node activate failed", error);
            String message = error.getMessage();
            if (message == null) {
                message = "Node \u670d\u52a1\u542f\u52a8\u5931\u8d25";
            }
            return TuplesKt.to(Boolean.FALSE, message);
        }
    }

    public final Object deactivateNode(Continuation completion) {
        Object result = BuildersKt.withContext(Dispatchers.getIO(),
                new ApiConfigViewModel$deactivateNode$2(null), completion);
        if (result == IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
            return result;
        }
        return Unit.INSTANCE;
    }

    // ---- B9b3c: traditional activation -----------------------------------------------
    // The machine clears the node sites, waits for the node teardown, then runs the host config
    // load and, when the loaded config names a spider, the jar load; each await is a cancellable
    // continuation the shipped callbacks resume.  Failures surface as (false, reason) pairs.

    public final Object activateTraditional(Activity activity, Continuation completion) {
        ApiConfigViewModel$activateTraditional$1 cont;
        if (completion instanceof ApiConfigViewModel$activateTraditional$1
                && ((((ApiConfigViewModel$activateTraditional$1) completion).label
                     & 0x80000000) != 0)) {
            cont = (ApiConfigViewModel$activateTraditional$1) completion;
            cont.label -= 0x80000000;
        } else {
            cont = new ApiConfigViewModel$activateTraditional$1(this, completion);
        }
        Object resumed = cont.result;
        Object suspended = IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        int label = cont.label;
        Activity current = activity;
        String spider = null;
        Ref.ObjectRef holder = null;
        if (label != 0) {
            if (label == 1) {
                current = (Activity) cont.L$0;
                ResultKt.throwOnFailure(resumed);
            } else if (label == 2) {
                current = (Activity) cont.L$0;
                ResultKt.throwOnFailure(resumed);
            } else if (label == 3) {
                holder = (Ref.ObjectRef) cont.L$2;
                spider = (String) cont.L$1;
                current = (Activity) cont.L$0;
                ResultKt.throwOnFailure(resumed);
                if (!((Boolean) resumed).booleanValue()) {
                    return TuplesKt.to(Boolean.FALSE,
                            "\u7ad9\u6e90 Jar \u52a0\u8f7d\u5931\u8d25");
                }
                LiveConfigStore.INSTANCE.syncFromApiConfig();
                return TuplesKt.to(Boolean.TRUE, holder.element);
            } else {
                okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m(
                        "call to 'resume' before 'invoke' with coroutine");
                return null;
            }
        } else {
            ResultKt.throwOnFailure(resumed);
            ApiConfig.get().clearNodeSites();
            NodeJsApiStore.INSTANCE.clearActive();
            cont.L$0 = activity;
            cont.label = 1;
            Object deactivated = deactivateNode(cont);
            if (deactivated == suspended) {
                return suspended;
            }
            current = activity;
        }
        if (label <= 1) {
            cont.L$0 = current;
            cont.label = 2;
            CancellableContinuationImpl config = new CancellableContinuationImpl(
                    IntrinsicsKt__IntrinsicsJvmKt.intercepted(cont), 1);
            config.initCancellability();
            ApiConfig.get().loadConfig(true,
                    new ApiConfigViewModel$activateTraditional$ok$1$1(config), current);
            Object loaded = config.getResult();
            if (loaded == IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
                DebugProbesKt.probeCoroutineSuspended(cont);
                return suspended;
            }
            resumed = loaded;
        }
        if (!((Boolean) resumed).booleanValue()) {
            return TuplesKt.to(Boolean.FALSE,
                    "\u52a0\u8f7d\u5931\u8d25\uff0c\u68c0\u67e5\u5730\u5740\u6216"
                    + "\u7f51\u7edc");
        }
        spider = ApiConfig.get().getSpider();
        if (spider == null) {
            spider = "";
        }
        holder = new Ref.ObjectRef();
        holder.element = "";
        if (spider.length() > 0) {
            cont.L$0 = current;
            cont.L$1 = spider;
            cont.L$2 = holder;
            cont.label = 3;
            CancellableContinuationImpl jar = new CancellableContinuationImpl(
                    IntrinsicsKt__IntrinsicsJvmKt.intercepted(cont), 1);
            jar.initCancellability();
            ApiConfig.get().loadJar(true, spider,
                    new ApiConfigViewModel$activateTraditional$jarReady$1$1(jar, holder));
            Object ready = jar.getResult();
            if (ready == IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
                DebugProbesKt.probeCoroutineSuspended(cont);
                return suspended;
            }
            if (!((Boolean) ready).booleanValue()) {
                return TuplesKt.to(Boolean.FALSE, "\u7ad9\u6e90 Jar \u52a0\u8f7d\u5931\u8d25");
            }
        }
        LiveConfigStore.INSTANCE.syncFromApiConfig();
        return TuplesKt.to(Boolean.TRUE, holder.element);
    }

    // ---- B9b3d: restoring the previous source ---------------------------------------
    // The machine ignores an empty target and a no-op restore, refuses a target that is no longer
    // persisted, then persists it, restores the home memory and refreshes before it either primes
    // the node runtime (both host calls wrapped in runCatching) or re-activates the traditional
    // path.

    public final Object restorePrevious(Activity activity, String target, String current,
            Continuation completion) {
        ApiConfigViewModel$restorePrevious$1 cont;
        if (completion instanceof ApiConfigViewModel$restorePrevious$1
                && ((((ApiConfigViewModel$restorePrevious$1) completion).label
                     & 0x80000000) != 0)) {
            cont = (ApiConfigViewModel$restorePrevious$1) completion;
            cont.label -= 0x80000000;
        } else {
            cont = new ApiConfigViewModel$restorePrevious$1(this, completion);
        }
        Object resumed = cont.result;
        Object suspended = IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        int label = cont.label;
        Activity act = activity;
        String targetLocal = target;
        String currentLocal = current;
        if (label == 3) {
            currentLocal = (String) cont.L$2;
            targetLocal = (String) cont.L$1;
            act = (Activity) cont.L$0;
            ResultKt.throwOnFailure(resumed);
            return Unit.INSTANCE;
        }
        if (label == 2) {
            currentLocal = (String) cont.L$2;
            targetLocal = (String) cont.L$1;
            act = (Activity) cont.L$0;
            try {
                ResultKt.throwOnFailure(resumed);
            } catch (Throwable ignored) {
                // the fetch step is wrapped in runCatching, so a failed resume is swallowed
            }
            return Unit.INSTANCE;
        }
        if (label != 0 && label != 1) {
            okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m(
                    "call to 'resume' before 'invoke' with coroutine");
            return null;
        }
        if (label == 1) {
            currentLocal = (String) cont.L$2;
            targetLocal = (String) cont.L$1;
            act = (Activity) cont.L$0;
            try {
                ResultKt.throwOnFailure(resumed);
            } catch (Throwable ignored) {
                // the cached-site apply is wrapped in runCatching as well
            }
        } else {
            ResultKt.throwOnFailure(resumed);
            if (targetLocal.length() == 0
                    || Intrinsics.areEqual(targetLocal, currentLocal)) {
                return Unit.INSTANCE;
            }
            List lines = readLines();
            boolean found = false;
            if (lines != null && !lines.isEmpty()) {
                for (Object element : lines) {
                    String raw = (String) element;
                    if (Intrinsics.areEqual(HistoryHelper.getApiLineUrl(raw), targetLocal)) {
                        found = true;
                        break;
                    }
                }
            }
            if (!found) {
                return Unit.INSTANCE;
            }
            Hawk.put("api_url", targetLocal);
            restoreHome(targetLocal);
            refresh();
            if (!NodeJsApiStore.INSTANCE.isNodeUrl(targetLocal)) {
                NodeJsApiStore.INSTANCE.clearActive();
                cont.L$0 = act;
                cont.L$1 = targetLocal;
                cont.L$2 = currentLocal;
                cont.label = 3;
                Object activated = activateTraditional(act, cont);
                if (activated == suspended) {
                    return suspended;
                }
                return Unit.INSTANCE;
            }
            NodeJsApiStore.INSTANCE.setActive(targetLocal);
            cont.L$0 = act;
            cont.L$1 = targetLocal;
            cont.L$2 = currentLocal;
            cont.label = 1;
            try {
                Object cached = NodeJsSpiderService.INSTANCE.applyCachedSites(act, cont);
                if (cached == suspended) {
                    return suspended;
                }
            } catch (Throwable ignored) {
                // runCatching: a failed cached-site apply must not stop the merge
            }
        }
        cont.L$0 = act;
        cont.L$1 = targetLocal;
        cont.L$2 = currentLocal;
        cont.label = 2;
        try {
            Object merged = NodeJsSpiderService.fetchAndMergeSites$default(
                    NodeJsSpiderService.INSTANCE, act, false, cont, 2, null);
            if (merged == suspended) {
                return suspended;
            }
        } catch (Throwable ignored) {
            // runCatching: a failed merge is swallowed as well
        }
        return Unit.INSTANCE;
    }

    // Compile-only declarations for members the migrated bodies call; their released bodies are
    // kept (the two line-store delegates were migrated earlier by S1-3).

    public final List readLines() {
        throw new AssertionError("compile-only");
    }

    public final void writeLines(Function1 transform) {
        throw new AssertionError("compile-only");
    }
}
