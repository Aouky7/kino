// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data.live;

/** Compile-only mirror of the shipped live configuration store the activation resyncs. */
public final class LiveConfigStore {

    public static final LiveConfigStore INSTANCE = null;

    public void syncFromApiConfig() {
        throw new AssertionError("compile stub");
    }
}
