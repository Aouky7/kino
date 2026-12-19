// B5b harness double: records proxy rule parsing instead of building a live client list.
package com.github.tvbox.osc.bean;

import com.google.gson.JsonElement;
import java.util.ArrayList;
import java.util.List;

public final class ProxyRule {
    public static final List<String> calls = new ArrayList<String>();

    private ProxyRule() { }

    public static void reset() { calls.clear(); }

    public static List arrayFrom(JsonElement element) {
        calls.add("arrayFrom:" + (element == null ? "null" : element.toString()));
        if (element != null && element.toString().contains("boom")) {
            throw new IllegalStateException("boom");
        }
        return new ArrayList();
    }
}
