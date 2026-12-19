// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function2;

/**
 * Compile-only mirror of the shipped continuation {@code remove} launches when the last line is
 * gone; its {@code invokeSuspend} body stays in the released DEX.
 */
public final class ApiConfigViewModel$remove$2 implements Function2 {

    public ApiConfigViewModel$remove$2(ApiConfigViewModel owner, Function0 callback,
            Continuation completion) {
        throw new AssertionError("compile stub");
    }

    public Object invoke(Object first, Object second) {
        throw new AssertionError("compile stub");
    }
}
