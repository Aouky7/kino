// B5d harness double: returns the scripted live list instead of parsing m3u text.
package com.github.tvbox.osc.util.live;

import com.google.gson.JsonArray;
import java.util.ArrayList;
import java.util.List;

public final class TxtSubscribe {
    public static final List<String> calls = new ArrayList<String>();
    public static JsonArray result = new JsonArray();

    private TxtSubscribe() { }

    public static void reset() {
        calls.clear();
        result = new JsonArray();
    }

    public static JsonArray parseToJsonArray(String text) {
        calls.add("parseToJsonArray:" + (text == null ? "null" : text.length()));
        return result;
    }
}
