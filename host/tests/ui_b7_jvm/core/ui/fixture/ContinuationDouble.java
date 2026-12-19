package core.ui.fixture;

import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;

/** Completion double: the replay never resumes it. */
public final class ContinuationDouble implements Continuation<Object> {
    @Override
    public CoroutineContext getContext() {
        return null;
    }

    @Override
    public void resumeWith(Object result) {
        SchedulerBridge.event("continuation.resume:" + String.valueOf(result));
    }
}
