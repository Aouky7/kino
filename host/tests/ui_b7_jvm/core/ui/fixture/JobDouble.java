package core.ui.fixture;

import java.util.concurrent.CancellationException;

import kotlinx.coroutines.Job;

public final class JobDouble implements Job {
    public boolean cancelled;
    public String cause;

    @Override
    public void cancel(CancellationException reason) {
        cancelled = true;
        cause = String.valueOf(reason);
        SchedulerBridge.event("job.cancel:" + cause);
    }
}
