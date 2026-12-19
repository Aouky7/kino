// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import android.app.Activity;
import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;

/**
 * Compile-only mirror of the shipped continuation {@code clearNodeCache} launches; its
 * {@code invokeSuspend} body stays in the released DEX.
 */
public final class ApiConfigViewModel$clearNodeCache$1 implements Function2 {

    public ApiConfigViewModel$clearNodeCache$1(Activity activity, ApiLine line,
            Function0 done, Function1 callback, Continuation completion) {
        throw new AssertionError("compile stub");
    }

    public Object invoke(Object first, Object second) {
        throw new AssertionError("compile stub");
    }
}
