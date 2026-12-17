package com.github.tvbox.osc.mobile.data;

import java.util.List;

/**
 * Compile-only stub for the shipped {@code SourceSearchEntry} data class. The released UI DEX
 * owns this class; only its constructor and {@code getItems()} descriptor are needed to type
 * check the Java copy of {@code SearchViewModel.publishResult}.
 */
public final class SourceSearchEntry {

    private SourceSearchEntry() {
    }

    public SourceSearchEntry(String key, String name, boolean loading, List items) {
        throw new AssertionError("compile stub");
    }

    public String getKey() {
        throw new AssertionError("compile stub");
    }

    public String getName() {
        throw new AssertionError("compile stub");
    }

    public boolean getLoading() {
        throw new AssertionError("compile stub");
    }

    public List getItems() {
        throw new AssertionError("compile stub");
    }
}
