package core.ui.fixture;

import kotlinx.coroutines.ExecutorCoroutineDispatcher;

/** Records the dispatcher close the runtime teardown performs. */
public final class DispatcherDouble extends ExecutorCoroutineDispatcher {
    public boolean closed;

    @Override
    public void close() {
        closed = true;
        SchedulerBridge.event("dispatcher.close");
    }
}