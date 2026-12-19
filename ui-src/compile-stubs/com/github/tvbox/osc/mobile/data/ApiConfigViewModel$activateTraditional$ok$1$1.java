// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import com.github.tvbox.osc.api.ApiConfig$LoadConfigCallback;
import kotlinx.coroutines.CancellableContinuation;

/**
 * Compile-only mirror of the shipped load callback the first cancellable point installs; its body
 * resumes the continuation and stays in the released DEX.
 */
public final class ApiConfigViewModel$activateTraditional$ok$1$1
        implements ApiConfig$LoadConfigCallback {

    public ApiConfigViewModel$activateTraditional$ok$1$1(
            CancellableContinuation continuation) {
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
