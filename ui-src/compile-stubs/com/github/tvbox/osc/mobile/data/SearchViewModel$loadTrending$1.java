// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function2;

/**
 * Compile-only mirror of the shipped trending refresh block
 * {@code SearchViewModel$loadTrending$1}. Only the constructor and the {@link Function2} ABI are
 * named by the rebuilt {@code loadTrending}; the released body stays in the DEX.
 */
public final class SearchViewModel$loadTrending$1 implements Function2 {

    public SearchViewModel$loadTrending$1(SearchViewModel owner, boolean hasData, int cat,
            boolean forceRefresh, Continuation completion) {
    }

    public Object invoke(Object first, Object second) {
        return null;
    }
}
