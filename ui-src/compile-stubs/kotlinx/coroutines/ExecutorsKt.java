// Compile-only declaration; never include in a runtime artifact.
package kotlinx.coroutines;

import java.util.concurrent.ExecutorService;

public final class ExecutorsKt {
    private ExecutorsKt() {
    }

    public static ExecutorCoroutineDispatcher from(ExecutorService executor) {
        throw new AssertionError("compile stub");
    }
}
