// Compile-only declaration; never include in a runtime artifact.
package com.lzy.okgo;

import com.lzy.okgo.request.GetRequest;

public class OkGo {
    public static GetRequest get(String url) { throw new AssertionError("compile-only"); }
}
