// Compile-only declaration; never include in a runtime artifact.
package kotlinx.coroutines;

import kotlin.coroutines.Continuation;

/** Compile-only mirror of the shipped cancellable continuation the callbacks resume. */
public interface CancellableContinuation<T> extends Continuation<T> {
}
