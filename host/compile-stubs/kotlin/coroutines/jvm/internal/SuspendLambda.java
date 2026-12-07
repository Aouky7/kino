// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.coroutines.jvm.internal;
public abstract class SuspendLambda extends ContinuationImpl {
 public SuspendLambda(int arity, kotlin.coroutines.Continuation continuation) { super(continuation); }
}
