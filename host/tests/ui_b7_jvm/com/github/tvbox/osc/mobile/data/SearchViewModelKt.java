package com.github.tvbox.osc.mobile.data;

import java.net.URLEncoder;
import java.util.Map;

import org.json.JSONObject;

import core.ui.fixture.SchedulerBridge;

/**
 * Scripted double for the shipped HTTP helper: records the request and serves one canned JSON
 * body.
 *
 * <p>The real owner opens an {@code HttpURLConnection}; the replay must not touch the network, so
 * this class answers instead and the parsers keep their real {@code org.json} work.  The Quark
 * URL carries a cache-busting millisecond parameter, so the recorded URL replaces that value
 * with a placeholder to keep both replay sides comparable.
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

    private static String normalize(String url) {
        return url.replaceAll("([?&]_=)\\d+", "$1<millis>");
    }

    // The checked exception only exists in this desk JVM port; the released caller is Kotlin.
    public static JSONObject httpGetJson(String url, Map headers, String userAgent)
            throws org.json.JSONException {
        SchedulerBridge.network("httpGetJson:" + normalize(url));
        if (failing) {
            throw new IllegalStateException("scripted failure");
        }
        return new JSONObject(payload);
    }

    public static JSONObject httpPostJson(String url, String body, Map headers, String userAgent)
            throws org.json.JSONException {
        SchedulerBridge.network("httpPostJson:" + normalize(url) + ":" + body);
        if (failing) {
            throw new IllegalStateException("scripted failure");
        }
        return new JSONObject(payload);
    }

    /** The Kotlin default-argument bridge the shipped fetchers call; same defaults as the DEX. */
    public static JSONObject httpGetJson$default(String url, Map headers, String userAgent,
            int mask, Object marker) throws org.json.JSONException {
        if ((mask & 2) != 0) {
            headers = kotlin.collections.MapsKt__MapsKt.emptyMap();
        }
        if ((mask & 4) != 0) {
            userAgent = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36";
        }
        return httpGetJson(url, headers, userAgent);
    }

    public static JSONObject httpPostJson$default(String url, String body, Map headers,
            String userAgent, int mask, Object marker) throws org.json.JSONException {
        if ((mask & 4) != 0) {
            headers = kotlin.collections.MapsKt__MapsKt.emptyMap();
        }
        if ((mask & 8) != 0) {
            userAgent = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36";
        }
        return httpPostJson(url, body, headers, userAgent);
    }

    public static String urlEncode(String value) {
        try {
            return URLEncoder.encode(value, "UTF-8");
        } catch (java.io.UnsupportedEncodingException error) {
            throw new AssertionError(error);
        }
    }
}
