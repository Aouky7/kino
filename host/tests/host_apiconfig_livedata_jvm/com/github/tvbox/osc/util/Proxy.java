// B6a harness double: records the live proxy request the direct fallback built.
package com.github.tvbox.osc.util;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

public final class Proxy {
    public static final List<String> calls = new ArrayList<String>();
    public static Object[] result = null;

    private Proxy() { }

    public static void reset() {
        calls.clear();
        result = null;
    }

    public static Object[] itv(Map map) {
        calls.add("itv:" + map.get("url") + "|" + map.get("go") + "|" + map.get("type"));
        return result;
    }
}
