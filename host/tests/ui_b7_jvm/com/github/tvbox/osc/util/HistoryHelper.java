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
}
