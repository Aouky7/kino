package kotlinx.coroutines;

import java.util.concurrent.ExecutorService;

import core.ui.fixture.DispatcherDouble;
import core.ui.fixture.SchedulerBridge;

/** Records the executor-to-dispatcher conversion; the dispatcher double is never closed. */
public final class ExecutorsKt {
    private ExecutorsKt() {
    }

    public static ExecutorCoroutineDispatcher from(ExecutorService executor) {
        SchedulerBridge.event("executors.from:" + (executor == null ? "null" : "set"));
        return new DispatcherDouble();
    }
}
