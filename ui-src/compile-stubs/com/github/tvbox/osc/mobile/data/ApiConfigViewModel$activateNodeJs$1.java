// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import kotlin.coroutines.Continuation;

/**
 * Compile-only mirror of the shipped continuation {@code activateNodeJs} resumes through.  Its
 * fields are read and written by the rebuilt state machine; the class itself stays released.
 */
public final class ApiConfigViewModel$activateNodeJs$1 implements Continuation {

    public Object L$0;

    public Object L$1;

    public int label;

    public Object result;

    public ApiConfigViewModel$activateNodeJs$1(ApiConfigViewModel owner,
            Continuation completion) {
        throw new AssertionError("compile stub");
    }

    public kotlin.coroutines.CoroutineContext getContext() {
        throw new AssertionError("compile stub");
    }

    public void resumeWith(Object result) {
        throw new AssertionError("compile stub");
    }
}
