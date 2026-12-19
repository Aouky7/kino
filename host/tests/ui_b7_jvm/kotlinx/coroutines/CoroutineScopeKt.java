package kotlinx.coroutines;

import core.ui.fixture.SchedulerBridge;
import kotlin.jvm.functions.Function2;

/** Records the scoped-coroutine call and returns a scripted value without running the block. */
public final class CoroutineScopeKt {
    private CoroutineScopeKt() {
    }

    public static Object coroutineScope(Function2 block,
            kotlin.coroutines.Continuation continuation) {
        SchedulerBridge.event("coroutineScope:"
                + (block == null ? "null" : block.getClass().getName()) + ":"
                + (continuation == null ? "null" : continuation.getClass().getName()));
        SchedulerBridge.lastBlock = block;
        SchedulerBridge.lastContinuation = continuation;
        if (SchedulerBridge.coroutineScopeHook != null) {
            SchedulerBridge.coroutineScopeHook.accept(block);
        }
        return SchedulerBridge.coroutineScopeResult;
    }
}
