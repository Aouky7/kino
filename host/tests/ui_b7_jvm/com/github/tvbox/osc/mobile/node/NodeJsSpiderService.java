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

    /** Scripted merge result; when set, the fetch throws it instead of returning a count. */
    public static Object mergedCount = Integer.valueOf(2);

    public static Exception fetchError;

    public static Object fetchAndMergeSites$default(NodeJsSpiderService service,
            android.content.Context context, boolean force,
            kotlin.coroutines.Continuation completion, int mask, Object marker)
            throws Exception {
        SchedulerBridge.event("node.fetchAndMergeSites:"
                + (context == null ? "null" : context.getClass().getName()) + ":" + force
                + ":" + mask);
        if (fetchError != null) {
            Exception error = fetchError;
            fetchError = null;
            throw error;
        }
        return mergedCount;
    }

    public static void setPhase(NodePhase phase) {
        FLOW.value = new NodeServiceState(phase);
    }
}
