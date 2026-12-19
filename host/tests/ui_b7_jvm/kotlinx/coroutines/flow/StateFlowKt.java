package kotlinx.coroutines.flow;

import core.ui.fixture.FakeStateFlow;
import core.ui.fixture.SchedulerBridge;

/** Public double for the package-private mutable-flow factory; hands back a controllable flow. */
public final class StateFlowKt {
    private StateFlowKt() {
    }

    public static MutableStateFlow MutableStateFlow(Object value) {
        SchedulerBridge.event("stateFlow.new");
        return new FakeStateFlow(value);
    }
}
