// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import java.util.List;

public final class TrendingGroup {

    public TrendingGroup(String name, String label, List items) {
        throw new AssertionError("compile stub");
    }

    public List getItems() {
        throw new AssertionError("compile stub");
    }
}
