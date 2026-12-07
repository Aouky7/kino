// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.coroutines; public interface Continuation<T> { CoroutineContext getContext(); void resumeWith(Object result); }
