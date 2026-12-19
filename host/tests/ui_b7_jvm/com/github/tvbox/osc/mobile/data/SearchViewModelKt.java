package com.github.tvbox.osc.mobile.data;

import java.util.Map;

import org.json.JSONObject;

import core.ui.fixture.SchedulerBridge;

/**
 * Scripted double for the shipped HTTP helper: records the URL and serves one canned JSON body.
 *
 * <p>The real owner opens a {@code HttpURLConnection}; the replay must not touch the network, so
 * this class answers instead and the parsers keep their real {@code org.json} work.
 */
public final class SearchViewModelKt {
    private static String payload = "{}";
    private static boolean failing;

    private SearchViewModelKt() {
    }

    public static void script(String body, boolean fail) {
        payload = body;
        failing = fail;
    }

    // The checked exception only exists in this desk JVM port; the released caller is Kotlin.
    public static JSONObject httpGetJson(String url, Map headers, String userAgent)
            throws org.json.JSONException {
        SchedulerBridge.network("httpGetJson:" + url);
        if (failing) {
            throw new IllegalStateException("scripted failure");
        }
        return new JSONObject(payload);
    }
}
