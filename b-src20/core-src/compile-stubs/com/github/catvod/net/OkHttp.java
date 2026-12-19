// Compile-only declaration; never include in a runtime artifact.
package com.github.catvod.net;

import java.util.Map;

public final class OkHttp {
    private OkHttp() { }

    public static String string(String url, Map<String, String> headers) { throw new AssertionError("compile-only"); }

    public static okhttp3.OkHttpClient client() { throw new AssertionError("compile-only"); }
}
