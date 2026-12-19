package core.ui.fixture;

import kotlinx.coroutines.Job;

public final class JobDouble implements Job {
    public boolean cancelled;

    @Override
    public void cancel() {
        cancelled = true;
        SchedulerBridge.event("job.cancel");
    }
}
