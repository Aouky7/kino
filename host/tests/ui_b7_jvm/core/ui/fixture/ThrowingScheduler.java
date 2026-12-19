package core.ui.fixture;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.ScheduledThreadPoolExecutor;
import java.util.concurrent.TimeUnit;

/** Fails every schedule call, so the caller's catch-all can be observed. */
public final class ThrowingScheduler extends ScheduledThreadPoolExecutor {
    public final List<String> calls = new ArrayList<String>();

    public ThrowingScheduler() {
        super(1);
    }

    @Override
    public ScheduledFuture<?> schedule(Runnable command, long delay, TimeUnit unit) {
        calls.add("schedule:" + delay);
        SchedulerBridge.event("scheduler.rejected." + delay);
        throw new java.util.concurrent.RejectedExecutionException("replay");
    }

    @Override
    public List<Runnable> shutdownNow() {
        calls.add("shutdownNow");
        return new ArrayList<Runnable>();
    }
}
