// Compile-only declaration; never include in a runtime artifact.
package com.lzy.okgo;

import com.lzy.okgo.request.GetRequest;

public class OkGo {
    public static OkGo getInstance() { throw new AssertionError("compile-only"); }
    public static GetRequest get(String url) { throw new AssertionError("compile-only"); }
    public void cancelTag(Object tag) { throw new AssertionError("compile-only"); }
}
