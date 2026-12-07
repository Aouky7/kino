// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.coroutines.jvm.internal;
public abstract class ContinuationImpl implements kotlin.coroutines.Continuation<Object> {
 public ContinuationImpl(kotlin.coroutines.Continuation continuation) { throw new AssertionError(); }
 public kotlin.coroutines.CoroutineContext getContext() { throw new AssertionError(); }
 public void resumeWith(Object result) { throw new AssertionError(); }
 protected abstract Object invokeSuspend(Object result);
}
