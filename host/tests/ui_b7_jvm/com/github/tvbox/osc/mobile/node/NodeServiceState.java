package com.github.tvbox.osc.mobile.node;

/** Desk port of the shipped node service state: the apply path reads its phase. */
public final class NodeServiceState {

    private final NodePhase phase;

    public NodeServiceState(NodePhase phase) {
        this.phase = phase;
    }

    public NodePhase getPhase() {
        return phase;
    }
}
