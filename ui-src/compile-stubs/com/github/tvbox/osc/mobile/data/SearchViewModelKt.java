// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import java.util.Map;

import org.json.JSONObject;

/** Compile-only stub for the shipped HTTP helper the board fetchers call. */
public final class SearchViewModelKt {

    private SearchViewModelKt() {
    }

    public static JSONObject httpGetJson(String url, Map headers, String userAgent) {
        throw new AssertionError("compile stub");
    }

    public static JSONObject httpPostJson(String url, String body, Map headers, String userAgent) {
        throw new AssertionError("compile stub");
    }

    public static String urlEncode(String value) {
        throw new AssertionError("compile stub");
    }
}
