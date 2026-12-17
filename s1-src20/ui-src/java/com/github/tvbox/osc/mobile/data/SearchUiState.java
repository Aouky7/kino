package com.github.tvbox.osc.mobile.data;

import java.util.List;
import java.util.Map;
import java.util.Set;

import kotlin.Pair;
import kotlin.jvm.internal.Intrinsics;

/**
 * Editable Java copy of the shipped {@code com.github.tvbox.osc.mobile.data.SearchUiState} owner.
 *
 * <p>The released class is Kotlin compiled with R8: Nineteen read-only properties, a public
 * all-property constructor, {@code copy}, {@code equals}, {@code hashCode}, {@code toString},
 * {@code getHasKeyword}, {@code entryOf} and the nineteen getters. Two synthetic members stay with
 * the shipped bytecode because javac cannot express them:
 *
 * <ul>
 *   <li>{@code public synthetic constructor <init>(...;ILkotlin/jvm/internal/DefaultConstructorMarker;)V}
 *       — the default-argument bridge used by {@code copy$default}</li>
 *   <li>{@code public static synthetic copy$default(...)} — the mask-driven default fill</li>
 * </ul>
 *
 * Everything else is built from this file. {@code equals} keeps {@code Intrinsics.areEqual},
 * {@code hashCode} keeps the {@code 31 * result + member} chain and {@code toString} keeps the exact
 * {@code SearchUiState(input=..., ...)} layout so both sides stay interchangeable at runtime.
 */
public final class SearchUiState {

    public static final int $stable = 0;

    private final String input;

    private final String keyword;

    private final boolean searching;

    private final List<Pair> tabs;

    private final int selectedTab;

    private final Map<String, SourceSearchEntry> results;

    private final List<VodItem> aggregated;

    private final List<String> history;

    private final int resultViewMode;

    private final int trendingViewMode;

    private final int trendingCat;

    private final String trendingGroupKey;

    private final boolean trendingSwitching;

    private final TrendingState trending;

    private final List<String> suggestions;

    private final boolean suggestionsLoading;

    private final boolean showSuggestions;

    private final Set<String> blockedSources;

    private final boolean onlyDefaultSource;

    public SearchUiState(String input, String keyword, boolean searching, List tabs, int selectedTab,
            Map results, List aggregated, List history, int resultViewMode, int trendingViewMode,
            int trendingCat, String trendingGroupKey, boolean trendingSwitching, TrendingState trending,
            List suggestions, boolean suggestionsLoading, boolean showSuggestions, Set blockedSources,
            boolean onlyDefaultSource) {
        // The shipped class carries R8's inlined form of Kotlin's checkNotNullParameter: a bare
        // Object.getClass() call per non-null parameter. The shipped kotlin-stdlib owner keeps only
        // ten Intrinsics methods and has no checkNotNullParameter, so calling it would leave the
        // final DEX with an unresolvable cross-provider member.
        input.getClass();
        keyword.getClass();
        tabs.getClass();
        results.getClass();
        aggregated.getClass();
        history.getClass();
        trendingGroupKey.getClass();
        trending.getClass();
        suggestions.getClass();
        blockedSources.getClass();
        this.input = input;
        this.keyword = keyword;
        this.searching = searching;
        this.tabs = tabs;
        this.selectedTab = selectedTab;
        this.results = results;
        this.aggregated = aggregated;
        this.history = history;
        this.resultViewMode = resultViewMode;
        this.trendingViewMode = trendingViewMode;
        this.trendingCat = trendingCat;
        this.trendingGroupKey = trendingGroupKey;
        this.trendingSwitching = trendingSwitching;
        this.trending = trending;
        this.suggestions = suggestions;
        this.suggestionsLoading = suggestionsLoading;
        this.showSuggestions = showSuggestions;
        this.blockedSources = blockedSources;
        this.onlyDefaultSource = onlyDefaultSource;
    }

    public final String getInput() {
        return input;
    }

    public final String getKeyword() {
        return keyword;
    }

    public final boolean getSearching() {
        return searching;
    }

    public final List getTabs() {
        return tabs;
    }

    public final int getSelectedTab() {
        return selectedTab;
    }

    public final Map getResults() {
        return results;
    }

    public final List getAggregated() {
        return aggregated;
    }

    public final List getHistory() {
        return history;
    }

    public final int getResultViewMode() {
        return resultViewMode;
    }

    public final int getTrendingViewMode() {
        return trendingViewMode;
    }

    public final int getTrendingCat() {
        return trendingCat;
    }

    public final String getTrendingGroupKey() {
        return trendingGroupKey;
    }

    public final boolean getTrendingSwitching() {
        return trendingSwitching;
    }

    public final TrendingState getTrending() {
        return trending;
    }

    public final List getSuggestions() {
        return suggestions;
    }

    public final boolean getSuggestionsLoading() {
        return suggestionsLoading;
    }

    public final boolean getShowSuggestions() {
        return showSuggestions;
    }

    public final Set getBlockedSources() {
        return blockedSources;
    }

    public final boolean getOnlyDefaultSource() {
        return onlyDefaultSource;
    }

    /** Computed property: the query is "active" only for a non-empty keyword. */
    public final boolean getHasKeyword() {
        return keyword.length() > 0;
    }

    /** Result bucket for one source key; an unknown key simply yields {@code null}. */
    public final SourceSearchEntry entryOf(String key) {
        key.getClass();
        return (SourceSearchEntry) results.get(key);
    }

    public final SearchUiState copy(String input, String keyword, boolean searching, List tabs,
            int selectedTab, Map results, List aggregated, List history, int resultViewMode,
            int trendingViewMode, int trendingCat, String trendingGroupKey, boolean trendingSwitching,
            TrendingState trending, List suggestions, boolean suggestionsLoading, boolean showSuggestions,
            Set blockedSources, boolean onlyDefaultSource) {
        input.getClass();
        keyword.getClass();
        tabs.getClass();
        results.getClass();
        aggregated.getClass();
        history.getClass();
        trendingGroupKey.getClass();
        trending.getClass();
        suggestions.getClass();
        blockedSources.getClass();
        return new SearchUiState(input, keyword, searching, tabs, selectedTab, results, aggregated,
                history, resultViewMode, trendingViewMode, trendingCat, trendingGroupKey,
                trendingSwitching, trending, suggestions, suggestionsLoading, showSuggestions,
                blockedSources, onlyDefaultSource);
    }

    @Override
    public boolean equals(Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof SearchUiState)) {
            return false;
        }
        SearchUiState that = (SearchUiState) other;
        if (!Intrinsics.areEqual(this.input, that.input)) {
            return false;
        }
        if (!Intrinsics.areEqual(this.keyword, that.keyword)) {
            return false;
        }
        if (this.searching != that.searching) {
            return false;
        }
        if (!Intrinsics.areEqual(this.tabs, that.tabs)) {
            return false;
        }
        if (this.selectedTab != that.selectedTab) {
            return false;
        }
        if (!Intrinsics.areEqual(this.results, that.results)) {
            return false;
        }
        if (!Intrinsics.areEqual(this.aggregated, that.aggregated)) {
            return false;
        }
        if (!Intrinsics.areEqual(this.history, that.history)) {
            return false;
        }
        if (this.resultViewMode != that.resultViewMode) {
            return false;
        }
        if (this.trendingViewMode != that.trendingViewMode) {
            return false;
        }
        if (this.trendingCat != that.trendingCat) {
            return false;
        }
        if (!Intrinsics.areEqual(this.trendingGroupKey, that.trendingGroupKey)) {
            return false;
        }
        if (this.trendingSwitching != that.trendingSwitching) {
            return false;
        }
        if (!Intrinsics.areEqual(this.trending, that.trending)) {
            return false;
        }
        if (!Intrinsics.areEqual(this.suggestions, that.suggestions)) {
            return false;
        }
        if (this.suggestionsLoading != that.suggestionsLoading) {
            return false;
        }
        if (this.showSuggestions != that.showSuggestions) {
            return false;
        }
        if (!Intrinsics.areEqual(this.blockedSources, that.blockedSources)) {
            return false;
        }
        return this.onlyDefaultSource == that.onlyDefaultSource;
    }

    @Override
    public int hashCode() {
        int result = input.hashCode();
        result = result * 31 + keyword.hashCode();
        result = result * 31 + Boolean.hashCode(searching);
        result = result * 31 + tabs.hashCode();
        result = result * 31 + Integer.hashCode(selectedTab);
        result = result * 31 + results.hashCode();
        result = result * 31 + aggregated.hashCode();
        result = result * 31 + history.hashCode();
        result = result * 31 + Integer.hashCode(resultViewMode);
        result = result * 31 + Integer.hashCode(trendingViewMode);
        result = result * 31 + Integer.hashCode(trendingCat);
        result = result * 31 + trendingGroupKey.hashCode();
        result = result * 31 + Boolean.hashCode(trendingSwitching);
        result = result * 31 + trending.hashCode();
        result = result * 31 + suggestions.hashCode();
        result = result * 31 + Boolean.hashCode(suggestionsLoading);
        result = result * 31 + Boolean.hashCode(showSuggestions);
        result = result * 31 + blockedSources.hashCode();
        return result * 31 + Boolean.hashCode(onlyDefaultSource);
    }

    @Override
    public String toString() {
        return new StringBuilder("SearchUiState(input=")
                .append(input)
                .append(", keyword=")
                .append(keyword)
                .append(", searching=")
                .append(searching)
                .append(", tabs=")
                .append((Object) tabs)
                .append(", selectedTab=")
                .append(selectedTab)
                .append(", results=")
                .append((Object) results)
                .append(", aggregated=")
                .append((Object) aggregated)
                .append(", history=")
                .append((Object) history)
                .append(", resultViewMode=")
                .append(resultViewMode)
                .append(", trendingViewMode=")
                .append(trendingViewMode)
                .append(", trendingCat=")
                .append(trendingCat)
                .append(", trendingGroupKey=")
                .append(trendingGroupKey)
                .append(", trendingSwitching=")
                .append(trendingSwitching)
                .append(", trending=")
                .append((Object) trending)
                .append(", suggestions=")
                .append((Object) suggestions)
                .append(", suggestionsLoading=")
                .append(suggestionsLoading)
                .append(", showSuggestions=")
                .append(showSuggestions)
                .append(", blockedSources=")
                .append((Object) blockedSources)
                .append(", onlyDefaultSource=")
                .append(onlyDefaultSource)
                .append(")")
                .toString();
    }
}
