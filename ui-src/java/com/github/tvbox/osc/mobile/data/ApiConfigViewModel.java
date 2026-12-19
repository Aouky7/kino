package com.github.tvbox.osc.mobile.data;

import androidx.lifecycle.ViewModel;
import com.github.tvbox.osc.mobile.node.NodeJsApiStore;
import com.github.tvbox.osc.util.HistoryHelper;
import com.orhanobut.hawk.Hawk;
import java.util.ArrayList;
import kotlin.collections.CollectionsKt__CollectionsKt;
import java.util.List;
import kotlin.jvm.functions.Function1;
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

    // Compile-only declarations for members the migrated bodies call; their released bodies are
    // kept (the two line-store delegates were migrated earlier by S1-3).

    public final List readLines() {
        throw new AssertionError("compile-only");
    }

    public final void writeLines(Function1 transform) {
        throw new AssertionError("compile-only");
    }
}
