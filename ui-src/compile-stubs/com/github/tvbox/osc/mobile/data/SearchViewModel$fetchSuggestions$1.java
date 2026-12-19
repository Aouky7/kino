// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;

/**
 * Compile-only mirror of the shipped resume state class
 * {@code SearchViewModel$fetchSuggestions$1}: the spill slots, label and result cell the rebuilt
 * {@code fetchSuggestions} state machine uses. The released {@code invokeSuspend} stays in the
 * DEX; this class is never assembled into a runtime artifact.
 */
public final class SearchViewModel$fetchSuggestions$1 implements Continuation {

    public Object L$0;

    public Object L$1;

    public int label;

    public Object result;

    public SearchViewModel$fetchSuggestions$1(SearchViewModel owner, Continuation completion) {
    }

    public CoroutineContext getContext() {
        return null;
    }

    public void resumeWith(Object value) {
    }
}
