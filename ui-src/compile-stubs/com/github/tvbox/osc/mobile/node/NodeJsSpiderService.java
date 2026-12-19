// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.node;

import kotlinx.coroutines.flow.StateFlow;

/** Compile-only mirror of the shipped node spider service; the apply path reads its state flow. */
public final class NodeJsSpiderService {

    public static final NodeJsSpiderService INSTANCE = null;

    public StateFlow getState() {
        throw new AssertionError("compile stub");
    }

    public Object applyCachedSites(android.content.Context context,
            kotlin.coroutines.Continuation completion) {
        throw new AssertionError("compile stub");
    }

    public static Object fetchAndMergeSites$default(NodeJsSpiderService service,
            android.content.Context context, boolean force,
            kotlin.coroutines.Continuation completion, int mask, Object marker) {
        throw new AssertionError("compile stub");
    }
}
