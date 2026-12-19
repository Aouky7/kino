// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.node;

/** Compile-only mirror of the shipped node service state; the apply path reads its phase. */
public final class NodeServiceState {

    public NodePhase getPhase() {
        throw new AssertionError("compile stub");
    }
}
