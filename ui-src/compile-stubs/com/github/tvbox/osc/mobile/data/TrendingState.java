// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import java.util.List;

/** Compile-only stub for the shipped trending cell the refresh batch reads and copies. */
public class TrendingState {

    public TrendingState(boolean loading, boolean error, List groups) {
        throw new AssertionError("compile stub");
    }

    public List getGroups() {
        throw new AssertionError("compile stub");
    }
}
