// Compile-only declaration; never include in a runtime artifact.
package kotlinx.coroutines.sync;

/** Compile-only stub: the mutex factory the class initializer calls with its defaults. */
public final class MutexKt {
    private MutexKt() {
    }

    public static Mutex Mutex$default(boolean fair, int mask, Object marker) {
        throw new AssertionError("compile stub");
    }
}
