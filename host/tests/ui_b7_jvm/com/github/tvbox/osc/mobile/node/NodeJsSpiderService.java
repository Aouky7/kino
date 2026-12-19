package com.github.tvbox.osc.mobile.node;

import core.ui.fixture.FakeStateFlow;
import core.ui.fixture.SchedulerBridge;
import kotlinx.coroutines.flow.StateFlow;

/**
 * Desk port of the shipped node spider service, limited to the state flow the apply path reads.
 * The phase is a scripted static so a case can decide whether the node runtime is ready.
 */
public final class NodeJsSpiderService {

    public static final NodeJsSpiderService INSTANCE = new NodeJsSpiderService();

    private static final FakeStateFlow FLOW =
            new FakeStateFlow(new NodeServiceState(NodePhase.Ready));

    private NodeJsSpiderService() {
    }

    public StateFlow getState() {
        SchedulerBridge.event("node.state");
        return FLOW;
    }

    public static void setPhase(NodePhase phase) {
        FLOW.value = new NodeServiceState(phase);
    }
}
