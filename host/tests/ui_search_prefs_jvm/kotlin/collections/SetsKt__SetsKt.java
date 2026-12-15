package kotlin.collections;

import java.util.LinkedHashSet;
import java.util.Set;

/** Test double of {@code emptySet()} for the frozen seam. */
public final class SetsKt__SetsKt {

    private SetsKt__SetsKt() {
    }

    public static <T> Set<T> emptySet() {
        return new LinkedHashSet<T>();
    }
}
