package kotlin.collections;

import java.util.LinkedHashSet;
import java.util.Set;

/** Test double of the two collection helpers the source-blocking seam calls. */
public final class CollectionsKt___CollectionsKt {

    private CollectionsKt___CollectionsKt() {
    }

    public static <T> Set<T> toSet(Iterable<? extends T> source) {
        Set<T> out = new LinkedHashSet<T>();
        for (T item : source) {
            out.add(item);
        }
        return out;
    }

    public static <T> Set<T> toMutableSet(Iterable<? extends T> source) {
        return toSet(source);
    }
}
