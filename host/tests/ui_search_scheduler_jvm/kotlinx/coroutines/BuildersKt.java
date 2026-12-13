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
        SchedulerBridge.event("launch:" + SchedulerBridge.lastBlockClass + ":" + flags);
        Job job = new JobDouble();
        SchedulerBridge.lastJob = job;
        return job;
    }
}
