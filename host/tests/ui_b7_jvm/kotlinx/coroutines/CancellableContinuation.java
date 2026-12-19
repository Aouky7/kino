package kotlinx.coroutines;

import kotlin.coroutines.Continuation;

/** Public double of the shipped cancellable continuation the activation callbacks resume. */
public interface CancellableContinuation<T> extends Continuation<T> {

    boolean isActive();
}
