// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.coroutines.jvm.internal;
public final class DebugProbesKt {
    public static void probeCoroutineSuspended(kotlin.coroutines.Continuation continuation) { throw new AssertionError(); }
}
