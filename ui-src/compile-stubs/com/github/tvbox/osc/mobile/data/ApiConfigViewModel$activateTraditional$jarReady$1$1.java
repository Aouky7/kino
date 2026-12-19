// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import com.github.tvbox.osc.api.ApiConfig$LoadConfigCallback;
import kotlin.jvm.internal.Ref;
import kotlinx.coroutines.CancellableContinuation;

/**
 * Compile-only mirror of the shipped jar callback the second cancellable point installs; its body
 * resumes the continuation and keeps the spider name.
 */
public final class ApiConfigViewModel$activateTraditional$jarReady$1$1
        implements ApiConfig$LoadConfigCallback {

    public ApiConfigViewModel$activateTraditional$jarReady$1$1(
            CancellableContinuation continuation, Ref.ObjectRef spider) {
        throw new AssertionError("compile stub");
    }

    public void success() {
        throw new AssertionError("compile stub");
    }

    public void error(String message) {
        throw new AssertionError("compile stub");
    }

    public void notice(String message) {
        throw new AssertionError("compile stub");
    }
}
