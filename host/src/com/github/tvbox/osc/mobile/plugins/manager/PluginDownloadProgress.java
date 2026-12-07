package com.github.tvbox.osc.mobile.plugins.manager;

import kotlin.jvm.internal.Intrinsics;

public final class PluginDownloadProgress {
    public static final int $stable;
    static { $stable = 0; }
    private final long received;
    private final Long total;

    public PluginDownloadProgress(long received, Long total) {
        this.received = received;
        this.total = total;
    }

    public boolean equals(Object other) {
        if (this == other) return true;
        if (!(other instanceof PluginDownloadProgress)) return false;
        PluginDownloadProgress progress = (PluginDownloadProgress) other;
        return received == progress.received && Intrinsics.areEqual(total, progress.total);
    }

    public final long getReceived() { return received; }

    public final Long getTotal() { return total; }

    public int hashCode() {
        return Long.hashCode(received) * 31 + (total == null ? 0 : ((Object) total).hashCode());
    }

    public String toString() {
        StringBuilder text = new StringBuilder("PluginDownloadProgress(received=");
        text.append(received);
        text.append(", total=");
        text.append((Object) total);
        text.append(")");
        return text.toString();
    }
}
