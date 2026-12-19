package com.github.tvbox.osc.util;

import core.ui.fixture.SchedulerBridge;

/** Records the search-history side effect the search path performs; nothing is persisted. */
public final class HistoryHelper {
    private HistoryHelper() {
    }

    public static void setSearchHistory(String keyword) {
        SchedulerBridge.event("history:" + keyword);
    }

    public static void clearSearchHistory() {
        SchedulerBridge.event("history.clear");
    }

    /** Desk port of the shipped tab-separated line builder (name, then url). */
    public static String buildApiLine(String name, String url) {
        String n = name == null ? "" : name.trim();
        String u = url == null ? "" : url.trim();
        if (n.isEmpty()) {
            n = u;
        }
        return n + "\t" + u;
    }

    public static String getApiLineName(String line) {
        if (line == null) {
            return "";
        }
        int index = line.indexOf('\t');
        if (index >= 0) {
            line = line.substring(0, index);
        }
        return line.trim();
    }

    public static String getApiLineUrl(String line) {
        if (line == null) {
            return "";
        }
        int index = line.indexOf('\t');
        if (index >= 0) {
            line = line.substring(index + 1);
        }
        return line.trim();
    }
}
