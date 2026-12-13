package com.github.tvbox.osc.mobile.data;

import java.util.List;
import java.util.Map;
import java.util.Set;

public class SearchUiState {
    private SearchUiState() {
    }

    public String getInput() {
        throw new AssertionError("compile stub");
    }

    public Map getResults() {
        throw new AssertionError("compile stub");
    }

    public List getTabs() {
        throw new AssertionError("compile stub");
    }

    public static SearchUiState copy$default(SearchUiState self, String query, String token,
            boolean loading, List<Object> entries, int tab, Map<Object, Object> sources,
            List<Object> results, List<Object> suggestions, int activeCount, int finishedCount,
            int viewMode, String error, boolean onlyDefault, TrendingState trending,
            List<Object> trendingItems, boolean showSuggestions, boolean paused, Set<Object> blocked,
            boolean historyVisible, int mask, Object marker) {
        return self;
    }
}
