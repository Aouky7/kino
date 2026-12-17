// Compile-only declaration; never include in a runtime artifact.
// Non-generic on purpose: a generic `convertResponse` would make javac emit a
// bridge method (and a MethodParameters annotation) that the Kotlin-authored
// reference class does not carry.
package com.lzy.okgo.callback;

import com.lzy.okgo.model.Response;

public abstract class AbsCallback implements Callback {
    public String convertResponse(okhttp3.Response response) throws Throwable {
        throw new AssertionError("compile-only");
    }

    public void onSuccess(Response response) { }

    public void onError(Response response) { }
}
