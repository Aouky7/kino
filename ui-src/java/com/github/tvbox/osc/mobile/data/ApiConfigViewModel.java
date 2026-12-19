package com.github.tvbox.osc.mobile.data;

import android.app.Activity;
import androidx.lifecycle.ViewModelKt;
import androidx.lifecycle.ViewModel;
import com.github.tvbox.osc.mobile.node.NodeJsApiStore;
import com.github.tvbox.osc.util.HistoryHelper;
import com.orhanobut.hawk.Hawk;
import java.util.ArrayList;
import kotlin.collections.CollectionsKt__CollectionsKt;
import java.util.List;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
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

    // Compile-only declarations for members the migrated bodies call; their released bodies are
    // kept (the two line-store delegates were migrated earlier by S1-3).

    public final List readLines() {
        throw new AssertionError("compile-only");
    }

    public final void writeLines(Function1 transform) {
        throw new AssertionError("compile-only");
    }
}
