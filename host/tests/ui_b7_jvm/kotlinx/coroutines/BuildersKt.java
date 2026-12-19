package kotlinx.coroutines;

import kotlin.coroutines.CoroutineContext;

import core.ui.fixture.JobDouble;
import core.ui.fixture.SchedulerBridge;
import kotlin.jvm.functions.Function2;

/** Returns a job double without dispatching; the block class is recorded, never invoked. */
public final class BuildersKt {
    private BuildersKt() {
    }

    public static final Job launch$default(CoroutineScope scope, CoroutineContext context,
            CoroutineStart start, Function2<?, ?, ?> block, int flags, Object marker) {
        SchedulerBridge.lastBlockClass = block == null ? "null" : block.getClass().getName();
        SchedulerBridge.lastBlock = block;
        SchedulerBridge.event("launch:" + SchedulerBridge.lastBlockClass + ":" + flags);
        Job job = new JobDouble();
        SchedulerBridge.lastJob = job;
        return job;
    }

    /** Records the context switch and returns a scripted value without running the block. */
    public static final Object withContext(CoroutineContext context, Function2 block,
            kotlin.coroutines.Continuation continuation) {
        SchedulerBridge.event("withContext:"
                + (context == null ? "null" : context.getClass().getName()) + ":"
                + (block == null ? "null" : block.getClass().getName()) + ":"
                + (continuation == null ? "null" : continuation.getClass().getName()));
        return "CONTEXT-RESULT";
    }
}
