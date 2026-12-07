// Compile-only ABI fixture; never include in a runtime artifact.
package kotlinx.coroutines;
public final class NonCancellable implements Job, kotlin.coroutines.CoroutineContext {
    public static final NonCancellable INSTANCE = null;
}
