// B5b harness double: records proxy/DNS list pushes.
package com.github.tvbox.osc.util;

import java.util.ArrayList;
import java.util.List;

public abstract class OkGoHelper {
    public static final List<String> calls = new ArrayList<String>();

    public static void reset() { calls.clear(); }

    public static void setProxyList(List list) {
        calls.add("setProxyList:" + (list == null ? "null" : list.size()));
    }

    public static void setDnsList() {
        calls.add("setDnsList");
    }

    public static okhttp3.OkHttpClient getDefaultClient() {
        calls.add("getDefaultClient");
        return null;
    }
}
