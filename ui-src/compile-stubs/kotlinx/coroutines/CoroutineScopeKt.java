// Compile-only declaration; never include in a runtime artifact.
package kotlinx.coroutines;

import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function2;

/** Compile-only stub: the scoped coroutine builder the suggestion fan-out hands its block to. */
public final class CoroutineScopeKt {

    private CoroutineScopeKt() {
    }

    public static Object coroutineScope(Function2 block, Continuation continuation) {
        throw new AssertionError("compile stub");
    }
}
