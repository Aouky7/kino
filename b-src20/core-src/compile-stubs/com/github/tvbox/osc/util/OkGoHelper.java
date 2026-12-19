// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

public abstract class OkGoHelper {
    public static void setDnsList() { throw new AssertionError("compile-only"); }

    public static okhttp3.OkHttpClient getDefaultClient() { throw new AssertionError("compile-only"); }

    public static void setProxyList(java.util.List list) { throw new AssertionError("compile-only"); }
}
