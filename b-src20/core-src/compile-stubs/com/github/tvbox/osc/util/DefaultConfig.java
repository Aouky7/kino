// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

import com.google.gson.JsonObject;
import java.util.ArrayList;

public final class DefaultConfig {
    private DefaultConfig() { }

    public static boolean isVideoFormat(String url) { throw new AssertionError("compile-only"); }
    public static String checkReplaceProxy(String url) { throw new AssertionError("compile-only"); }
    public static String safeJsonString(JsonObject object, String key, String fallback) {
        throw new AssertionError("compile-only");
    }
    public static int safeJsonInt(JsonObject object, String key, int fallback) {
        throw new AssertionError("compile-only");
    }
    public static ArrayList safeJsonStringList(JsonObject object, String key) {
        throw new AssertionError("compile-only");
    }
}
