package kotlin.collections;

import java.util.Collections;
import java.util.Set;

/** Public double for the package-private Kotlin set facade; same empty-set contract. */
public class SetsKt__SetsKt {
    private SetsKt__SetsKt() {
    }

    public static final <T> Set<T> emptySet() {
        return Collections.emptySet();
    }
}
