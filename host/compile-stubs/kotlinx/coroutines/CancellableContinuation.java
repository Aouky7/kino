// Compile-only ABI fixture; never include in a runtime artifact.
package kotlinx.coroutines;
public interface CancellableContinuation extends kotlin.coroutines.Continuation<Object> {
    boolean isActive();
    boolean isCompleted();
    boolean isCancelled();
    void invokeOnCancellation(kotlin.jvm.functions.Function1 handler);
}
