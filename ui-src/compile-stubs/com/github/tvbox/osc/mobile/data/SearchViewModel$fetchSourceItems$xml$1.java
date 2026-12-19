// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import com.github.tvbox.osc.viewmodel.SourceViewModel;
import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function1;
import kotlinx.coroutines.CoroutineDispatcher;

/**
 * Compile-only mirror of the shipped XML search block
 * {@code SearchViewModel$fetchSourceItems$xml$1}. Only the constructor and the {@link Function1}
 * ABI are named by the rebuilt {@code fetchSourceItems}; the released body stays in the DEX.
 */
public final class SearchViewModel$fetchSourceItems$xml$1 implements Function1 {

    public SearchViewModel$fetchSourceItems$xml$1(CoroutineDispatcher crawler,
            SourceViewModel source, String sourceKey, String word, String token,
            Continuation completion) {
    }

    public Object invoke(Object value) {
        return null;
    }
}
