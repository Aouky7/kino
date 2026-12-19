// Compile-only declaration; never include in a runtime artifact.
package kotlinx.coroutines;

public final class Dispatchers {
    private Dispatchers() {
    }

    public static CoroutineDispatcher getIO() {
        throw new AssertionError("compile stub");
    }
}
