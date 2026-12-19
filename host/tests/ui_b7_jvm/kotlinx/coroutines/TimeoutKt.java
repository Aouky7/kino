package kotlinx.coroutines;

import core.ui.fixture.SchedulerBridge;

/** Records the timeout call and returns a scripted value without running the block. */
public final class TimeoutKt {
    private TimeoutKt() {
    }

    public static Object withTimeoutOrNull(long timeMillis, kotlin.jvm.functions.Function2 block,
            kotlin.coroutines.Continuation continuation) {
        SchedulerBridge.event("timeout:" + timeMillis + ":"
                + (block == null ? "null" : block.getClass().getName()) + ":"
                + (continuation == null ? "null" : continuation.getClass().getName()));
        SchedulerBridge.lastTimeoutBlock = block;
        SchedulerBridge.lastContinuation = continuation;
        if (SchedulerBridge.timeoutAction != null) {
            SchedulerBridge.timeoutAction.run();
        }
        return SchedulerBridge.timeoutResult;
    }
}
