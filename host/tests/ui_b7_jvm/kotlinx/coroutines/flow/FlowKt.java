package kotlinx.coroutines.flow;

import core.ui.fixture.SchedulerBridge;

/** Public double for the package-private read-only view factory; the mutable cell is reused. */
public final class FlowKt {
    private FlowKt() {
    }

    public static StateFlow asStateFlow(MutableStateFlow flow) {
        SchedulerBridge.event("flow.asStateFlow");
        return new core.ui.fixture.StateFlowDouble(flow);
    }
}
