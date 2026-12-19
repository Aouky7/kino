// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import java.util.List;
import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;

/**
 * Compile-only mirror of the shipped continuation {@code reorderCustomSources} launches; its
 * {@code invokeSuspend} body stays in the released DEX.
 */
public final class ApiConfigViewModel$reorderCustomSources$2 implements Function2 {

    public ApiConfigViewModel$reorderCustomSources$2(ApiConfigViewModel owner, List keys,
            Function1 callback, Continuation completion) {
        throw new AssertionError("compile stub");
    }

    public Object invoke(Object first, Object second) {
        throw new AssertionError("compile stub");
    }
}
