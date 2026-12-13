package com.github.tvbox.osc.util;

import core.search.fixture.SearchBridge;

/** Logging boundary double: records the trace stream instead of touching files or Android. */
public final class LOG {
    private LOG() { }

    public static void e(String message) { record("log.e", message); }

    public static void i(String message) { record("log.i", message); }

    public static void longE(String tag, String message) { record("log.longE", tag + "|" + message); }

    public static void longI(String tag, String message) { record("log.longI", tag + "|" + message); }

    public static void longLog(int level, String tag, String message) {
        record("log.longLog", level + "|" + tag + "|" + message);
    }

    public static void trace(String tag, String key, String name, String state, String detail) {
        record("log.trace", tag + "|" + key + "|" + name + "|" + state + "|" + detail);
    }

    private static void record(String channel, String payload) {
        SearchBridge.event(channel + ":" + payload);
    }
}
