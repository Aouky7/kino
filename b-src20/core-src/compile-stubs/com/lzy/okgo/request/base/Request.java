// Compile-only declaration; never include in a runtime artifact.
package com.lzy.okgo.request.base;

import com.lzy.okgo.callback.Callback;
import java.util.Map;

public class Request {
    public Request params(String key, String value, boolean[] replace) { throw new AssertionError("compile-only"); }
    public Request params(String key, int value, boolean[] replace) { throw new AssertionError("compile-only"); }
    public Request params(Map map, boolean[] replace) { throw new AssertionError("compile-only"); }
    public Request tag(Object tag) { throw new AssertionError("compile-only"); }
    public void execute(Callback callback) { throw new AssertionError("compile-only"); }
    public okhttp3.Response execute() { throw new AssertionError("compile-only"); }
}
