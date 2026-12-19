package kotlinx.coroutines;

import core.ui.fixture.SchedulerBridge;

/** Records the IO dispatcher lookup and hands back a shared dispatcher double. */
public final class Dispatchers {
    private static final CoroutineDispatcher IO = new CoroutineDispatcher() {
    };

    private Dispatchers() {
    }

    public static CoroutineDispatcher getIO() {
        SchedulerBridge.event("dispatchers.io");
        return IO;
    }
}
