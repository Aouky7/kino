package kotlinx.coroutines;

import core.ui.fixture.SchedulerBridge;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;

/**
 * Deterministic double of the shipped `suspendCancellableCoroutine` implementation.
 *
 * <p>The replay is single-threaded: the installed callback runs synchronously inside the scripted
 * host load, so {@code getResult} either returns what the callback resumed with or the suspension
 * marker.  The real class would need a dispatcher and a Job in the context.
 */
public class CancellableContinuationImpl<T> implements CancellableContinuation<T> {

    private final Continuation delegate;

    private Object value;

    private boolean resumed;

    public CancellableContinuationImpl(Continuation delegate, int mode) {
        this.delegate = delegate;
        SchedulerBridge.event("continuation.new:" + mode);
    }

    public void initCancellability() {
        SchedulerBridge.event("continuation.init");
    }

    public boolean isActive() {
        return !resumed;
    }

    public Object getResult() {
        if (resumed) {
            SchedulerBridge.event("continuation.result:" + String.valueOf(value));
            return value;
        }
        SchedulerBridge.event("continuation.suspended");
        return kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt
                .getCOROUTINE_SUSPENDED();
    }

    public CoroutineContext getContext() {
        return delegate == null ? null : delegate.getContext();
    }

    public void resumeWith(Object result) {
        resumed = true;
        value = result;
        SchedulerBridge.event("continuation.resumeWith:" + String.valueOf(result));
    }
}
