// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import android.app.Activity;
import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;

/**
 * Compile-only mirror of the shipped continuation {@code addCustomHttpSource} launches; its
 * {@code invokeSuspend} body stays in the released DEX.
 */
public final class ApiConfigViewModel$addCustomHttpSource$2 implements Function2 {

    public ApiConfigViewModel$addCustomHttpSource$2(Function1 callback,
            ApiConfigViewModel owner, Activity activity, String name, String url, String type,
            int siteType, String ext, String apiUrl, Continuation completion) {
        throw new AssertionError("compile stub");
    }

    public Object invoke(Object first, Object second) {
        throw new AssertionError("compile stub");
    }
}
