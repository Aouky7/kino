// B5a harness double: LOG drops Android logging and keeps a call log.
package com.github.tvbox.osc.util;

import java.util.ArrayList;
import java.util.List;

public final class LOG {
    public static final List<String> calls = new ArrayList<String>();

    private LOG() { }

    public static void reset() {
        calls.clear();
    }

    public static void i(String message) { calls.add("i:" + message); }
    public static void e(String message) { calls.add("e:" + message); }
}
