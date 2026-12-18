// B5a harness double: records safeJsonString lookups and applies the shipped contract.
package com.github.tvbox.osc.util;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.util.ArrayList;
import java.util.List;

public final class DefaultConfig {
    public static final List<String> calls = new ArrayList<String>();

    private DefaultConfig() { }

    public static void reset() { calls.clear(); }

    public static String safeJsonString(JsonObject object, String key, String fallback) {
        calls.add("safeJsonString:" + key);
        if (object == null || !object.has(key)) return fallback;
        JsonElement value = object.get(key);
        if (value == null || value.isJsonNull()) return fallback;
        if (!value.isJsonPrimitive()) return fallback;
        return value.getAsString();
    }

    public static boolean isVideoFormat(String url) { throw new AssertionError("double"); }
    public static String checkReplaceProxy(String url) { throw new AssertionError("double"); }
}
