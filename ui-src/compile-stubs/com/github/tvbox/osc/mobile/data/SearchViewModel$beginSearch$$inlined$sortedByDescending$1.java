// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

import java.util.Comparator;

/**
 * Compile-only mirror of the shipped comparator
 * {@code SearchViewModel$beginSearch$$inlined$sortedByDescending$1}, which orders sources with the
 * home source first. The released comparison stays in the DEX; only the constructor and the
 * {@link Comparator} ABI are named here.
 */
public final class SearchViewModel$beginSearch$$inlined$sortedByDescending$1 implements Comparator {

    public SearchViewModel$beginSearch$$inlined$sortedByDescending$1(String homeKey) {
    }

    public int compare(Object left, Object right) {
        return 0;
    }
}
