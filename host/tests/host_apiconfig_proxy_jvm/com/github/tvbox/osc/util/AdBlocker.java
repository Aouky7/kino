// B5a harness double: in-memory ad host list.
package com.github.tvbox.osc.util;

import java.util.ArrayList;
import java.util.List;

public final class AdBlocker {
    public static final List<String> hosts = new ArrayList<String>();
    public static int addCalls = 0;

    private AdBlocker() { }

    public static void reset() {
        hosts.clear();
        addCalls = 0;
    }

    public static boolean isEmpty() {
        return hosts.isEmpty();
    }

    public static boolean hasHost(String host) {
        return hosts.contains(host);
    }

    public static void addAdHost(String host) {
        hosts.add(host);
        addCalls++;
    }
}
