// B5b harness double: records every ruler call parseJson makes.
package com.github.tvbox.osc.util;

import java.util.ArrayList;
import java.util.List;

public final class VideoParseRuler {
    public static final List<String> calls = new ArrayList<String>();

    private VideoParseRuler() { }

    public static void reset() { calls.clear(); }

    public static void clearRule() { calls.add("clearRule"); }

    public static void addHostRule(String host, ArrayList rules) {
        calls.add("addHostRule:" + host + ":" + join(rules));
    }

    public static void addHostFilter(String host, ArrayList filters) {
        calls.add("addHostFilter:" + host + ":" + join(filters));
    }

    public static void addHostRegex(String host, ArrayList regex) {
        calls.add("addHostRegex:" + host + ":" + join(regex));
    }

    public static void addHostScript(String host, ArrayList scripts) {
        calls.add("addHostScript:" + host + ":" + join(scripts));
    }

    private static String join(List values) {
        StringBuilder out = new StringBuilder("[");
        for (int i = 0; i < values.size(); i++) {
            if (i > 0) out.append(',');
            out.append(values.get(i));
        }
        return out.append(']').toString();
    }
}
