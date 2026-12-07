// Compile-only ABI fixture; never include in a runtime artifact.
package kotlinx.coroutines;
public class CancellableContinuationImpl implements CancellableContinuation {
    public CancellableContinuationImpl(kotlin.coroutines.Continuation continuation, int resumeMode) { throw new AssertionError(); }
    public void initCancellability() { throw new AssertionError(); }
    public Object getResult() { throw new AssertionError(); }
    public boolean isActive() { throw new AssertionError(); }
    public boolean isCompleted() { throw new AssertionError(); }
    public boolean isCancelled() { throw new AssertionError(); }
    public void invokeOnCancellation(kotlin.jvm.functions.Function1 handler) { throw new AssertionError(); }
    public kotlin.coroutines.CoroutineContext getContext() { throw new AssertionError(); }
    public void resumeWith(Object result) { throw new AssertionError(); }
}
