package com.github.tvbox.osc.util;

import com.orhanobut.hawk.Hawk;
import java.util.ArrayList;
import java.util.List;

/**
 * Test double of the search-history helper the frozen class delegates clearing to.
 *
 * <p>Only {@code clearSearchHistory} is reached by the three migrated methods; the write helper
 * exists so the double has the same surface and records the same boundaries.
 */
public final class HistoryHelper {

    public static final List<String> EVENTS = new ArrayList<String>();
    public static final int LIMIT = 20;

    private HistoryHelper() {
    }

    @SuppressWarnings("unchecked")
    public static void setSearchHistory(String keyword) {
        EVENTS.add("set:" + keyword);
        List<Object> stored = Hawk.get("search_history", new ArrayList<Object>());
        List<Object> next = new ArrayList<Object>(stored);
        next.remove(keyword);
        next.add(0, keyword);
        while (next.size() > LIMIT) {
            next.remove(next.size() - 1);
        }
        Hawk.put("search_history", next);
    }

    public static void clearSearchHistory() {
        EVENTS.add("clear");
        Hawk.STORE.remove("search_history");
    }

    public static void reset() {
        EVENTS.clear();
    }
}
