// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import java.util.LinkedHashSet;
import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function2;

/**
 * Compile-only mirror of the shipped suggestion fan-out block
 * {@code SearchViewModel$fetchSuggestions$3}. Only the constructor and the {@link Function2} ABI
 * are named by the rebuilt {@code fetchSuggestions}; the released body stays in the DEX.
 */
public final class SearchViewModel$fetchSuggestions$3 implements Function2 {

    public SearchViewModel$fetchSuggestions$3(LinkedHashSet merged, SearchViewModel owner,
            String keyword, Continuation completion) {
    }

    public Object invoke(Object first, Object second) {
        return null;
    }
}
