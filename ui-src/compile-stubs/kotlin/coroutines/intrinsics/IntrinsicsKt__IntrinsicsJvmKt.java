// Compile-only declaration; never include in a runtime artifact.
package kotlin.coroutines.intrinsics;

import kotlin.coroutines.Continuation;

/** Compile-only mirror of the shipped interceptor lookup the cancellable continuation asks for. */
public class IntrinsicsKt__IntrinsicsJvmKt {

    public static Continuation intercepted(Continuation completion) {
        throw new AssertionError("compile stub");
    }
}
