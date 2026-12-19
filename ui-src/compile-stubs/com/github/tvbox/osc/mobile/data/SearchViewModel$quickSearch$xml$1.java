// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import com.github.tvbox.osc.viewmodel.SourceViewModel;
import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function1;

/**
 * Compile-only mirror of the shipped quick-search block
 * {@code SearchViewModel$quickSearch$xml$1}. Only the constructor and the {@link Function1} ABI
 * are named by the rebuilt {@code quickSearch}; the released body stays in the DEX.
 */
public final class SearchViewModel$quickSearch$xml$1 implements Function1 {

    public SearchViewModel$quickSearch$xml$1(SourceViewModel source, String sourceKey, String word,
            Continuation completion) {
    }

    public Object invoke(Object value) {
        return null;
    }
}
