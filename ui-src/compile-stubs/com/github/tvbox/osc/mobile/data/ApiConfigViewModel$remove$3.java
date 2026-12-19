// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import android.app.Activity;
import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function2;

/**
 * Compile-only mirror of the shipped continuation {@code remove} launches for a removed node line;
 * its {@code invokeSuspend} body stays in the released DEX.
 */
public final class ApiConfigViewModel$remove$3 implements Function2 {

    public ApiConfigViewModel$remove$3(Activity activity, ApiLine line,
            Continuation completion) {
        throw new AssertionError("compile stub");
    }

    public Object invoke(Object first, Object second) {
        throw new AssertionError("compile stub");
    }
}
