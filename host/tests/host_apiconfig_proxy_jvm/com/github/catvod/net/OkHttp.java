// B5f harness double: the fallback client is the scripted one.
package com.github.catvod.net;

import java.util.ArrayList;
import java.util.List;
import okhttp3.OkHttpClient;

public final class OkHttp {
    public static final List<String> calls = new ArrayList<String>();

    private OkHttp() { }

    public static void reset() {
        calls.clear();
    }

    public static OkHttpClient client() {
        calls.add("client");
        return new OkHttpClient();
    }
}
