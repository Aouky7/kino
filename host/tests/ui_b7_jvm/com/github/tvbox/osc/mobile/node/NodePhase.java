package com.github.tvbox.osc.mobile.node;

/**
 * Desk port of the shipped node phase marker.  The apply path only compares a phase identity
 * against {@code Ready}, so the twin keeps two singletons with the same field name.
 */
public final class NodePhase {

    public static final NodePhase Idle = new NodePhase("Idle");

    public static final NodePhase Ready = new NodePhase("Ready");

    private final String name;

    private NodePhase(String name) {
        this.name = name;
    }

    public String name() {
        return name;
    }

    @Override
    public String toString() {
        return name;
    }
}
