// Compile-only declaration; never include in a runtime artifact.
package kotlinx.coroutines;

import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;

/**
 * Compile-only mirror of the shipped cancellable continuation implementation the
 * `suspendCancellableCoroutine` points allocate.
 */
public class CancellableContinuationImpl<T> implements CancellableContinuation<T> {

    public CancellableContinuationImpl(Continuation completion, int mode) {
        throw new AssertionError("compile stub");
    }

    public void initCancellability() {
        throw new AssertionError("compile stub");
    }

    public Object getResult() {
        throw new AssertionError("compile stub");
    }

    public CoroutineContext getContext() {
        throw new AssertionError("compile stub");
    }

    public void resumeWith(Object result) {
        throw new AssertionError("compile stub");
    }
}
