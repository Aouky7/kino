// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

public final class DefaultConfig {
    private DefaultConfig() { }

    public static boolean isVideoFormat(String url) { throw new AssertionError("compile-only"); }
    public static String checkReplaceProxy(String url) { throw new AssertionError("compile-only"); }
    public static String safeJsonString(com.google.gson.JsonObject object, String key, String fallback) {
        throw new AssertionError("compile-only");
    }
}
