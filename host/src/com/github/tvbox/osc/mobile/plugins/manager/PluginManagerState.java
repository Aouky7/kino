package com.github.tvbox.osc.mobile.plugins.manager;

import com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller;
import java.util.List;
import java.util.Map;
import kotlin.collections.CollectionsKt__CollectionsKt;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;

/** Recovered from the fixed Hotfix2 DEX, including its retained model ABI. */
public final class PluginManagerState {
    public static final int $stable = PluginDownloadProgress.$stable;
    private final boolean error;
    private final Map<String, String> failures;
    private final List<PluginPackageInstaller.InstalledPlugin> installed;
    private final boolean loading;
    private final String message;
    private final PluginOperation operation;
    private final PluginDownloadProgress progress;
    private final boolean restartRequired;

    public PluginManagerState(List installed, boolean loading, PluginOperation operation,
            PluginDownloadProgress progress, String message, boolean error,
            boolean restartRequired, Map failures) {
        installed.getClass();
        operation.getClass();
        failures.getClass();
        this.installed = installed;
        this.loading = loading;
        this.operation = operation;
        this.progress = progress;
        this.message = message;
        this.error = error;
        this.restartRequired = restartRequired;
        this.failures = failures;
    }

    // The build restores the original synthetic flag on this constructor.
    public PluginManagerState(List installed, boolean loading, PluginOperation operation,
            PluginDownloadProgress progress, String message, boolean error,
            boolean restartRequired, Map failures, int mask, DefaultConstructorMarker marker) {
        if ((mask & 1) != 0) installed = CollectionsKt__CollectionsKt.emptyList();
        if ((mask & 2) != 0) loading = true;
        if ((mask & 4) != 0) operation = PluginOperation.IDLE;
        if ((mask & 8) != 0) progress = null;
        if ((mask & 0x10) != 0) message = null;
        if ((mask & 0x20) != 0) error = false;
        if ((mask & 0x40) != 0) restartRequired = false;
        if ((mask & 0x80) != 0) {
            failures = CapabilityBootstrap.pluginFailures();
            failures.getClass();
        }
        // Keep the default lookup and its null check before the primary argument checks.
        installed.getClass();
        operation.getClass();
        failures.getClass();
        this.installed = installed;
        this.loading = loading;
        this.operation = operation;
        this.progress = progress;
        this.message = message;
        this.error = error;
        this.restartRequired = restartRequired;
        this.failures = failures;
    }

    // The build restores the original synthetic flag on this method.
    public static PluginManagerState copy$default(PluginManagerState state, List installed,
            boolean loading, PluginOperation operation, PluginDownloadProgress progress,
            String message, boolean error, boolean restartRequired, Map failures,
            int mask, Object marker) {
        if ((mask & 1) != 0) installed = state.installed;
        if ((mask & 2) != 0) loading = state.loading;
        if ((mask & 4) != 0) operation = state.operation;
        if ((mask & 8) != 0) progress = state.progress;
        if ((mask & 0x10) != 0) message = state.message;
        if ((mask & 0x20) != 0) error = state.error;
        if ((mask & 0x40) != 0) restartRequired = state.restartRequired;
        if ((mask & 0x80) != 0) failures = state.failures;
        return state.copy(installed, loading, operation, progress, message,
                error, restartRequired, failures);
    }

    public final PluginManagerState copy(List installed, boolean loading,
            PluginOperation operation, PluginDownloadProgress progress, String message,
            boolean error, boolean restartRequired, Map failures) {
        installed.getClass();
        operation.getClass();
        failures.getClass();
        return new PluginManagerState(installed, loading, operation, progress,
                message, error, restartRequired, failures);
    }

    @Override public boolean equals(Object value) {
        if (this == value) return true;
        if (!(value instanceof PluginManagerState)) return false;
        PluginManagerState other = (PluginManagerState) value;
        if (!Intrinsics.areEqual(installed, other.installed)) return false;
        if (loading != other.loading) return false;
        if (operation != other.operation) return false;
        if (!Intrinsics.areEqual(progress, other.progress)) return false;
        if (!Intrinsics.areEqual(message, other.message)) return false;
        if (error != other.error) return false;
        if (restartRequired != other.restartRequired) return false;
        return Intrinsics.areEqual(failures, other.failures);
    }

    public final boolean getBusy() { return operation != PluginOperation.IDLE; }
    public final boolean getError() { return error; }
    public final Map getFailures() { return failures; }
    public final List getInstalled() { return installed; }
    public final boolean getLoading() { return loading; }
    public final String getMessage() { return message; }
    public final PluginOperation getOperation() { return operation; }
    public final PluginDownloadProgress getProgress() { return progress; }
    public final boolean getRestartRequired() { return restartRequired; }

    @Override public int hashCode() {
        int result = ((Object) installed).hashCode();
        result = result * 31 + Boolean.hashCode(loading);
        result = result * 31 + ((Object) operation).hashCode();
        result = result * 31 + (progress == null ? 0 : progress.hashCode());
        result = result * 31 + (message == null ? 0 : message.hashCode());
        result = result * 31 + Boolean.hashCode(error);
        result = result * 31 + Boolean.hashCode(restartRequired);
        return result * 31 + ((Object) failures).hashCode();
    }

    @Override public String toString() {
        return new StringBuilder("PluginManagerState(installed=")
                .append(installed).append(", loading=").append(loading)
                .append(", operation=").append(operation)
                .append(", progress=").append(progress)
                .append(", message=").append(message)
                .append(", error=").append(error)
                .append(", restartRequired=").append(restartRequired)
                .append(", failures=").append(failures).append(")").toString();
    }
}
