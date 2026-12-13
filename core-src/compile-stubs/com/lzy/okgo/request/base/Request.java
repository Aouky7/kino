// Compile-only declaration; never include in a runtime artifact.
package com.lzy.okgo.request.base;

import com.lzy.okgo.callback.Callback;

public class Request {
    public Request params(String key, String value, boolean[] replace) { throw new AssertionError("compile-only"); }
    public Request tag(Object tag) { throw new AssertionError("compile-only"); }
    public void execute(Callback callback) { throw new AssertionError("compile-only"); }
}
