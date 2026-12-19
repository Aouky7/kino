// Compile-only declaration; never include in a runtime artifact.
package kotlinx.coroutines;

public final class TimeoutKt {
    private TimeoutKt() {
    }

    public static Object withTimeoutOrNull(long timeMillis,
            kotlin.jvm.functions.Function2 block, kotlin.coroutines.Continuation continuation) {
        throw new AssertionError("compile stub");
    }
}
