package kotlin.collections;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * Public double for the package-private Kotlin collection facade the shipped class calls.
 *
 * <p>Not final: the stdlib keeps {@code CollectionsKt} and the other facades as subclasses of this
 * class, so shadowing it with a final class breaks class linking.
 */
public class CollectionsKt___CollectionsKt {
    private CollectionsKt___CollectionsKt() {
    }

    public static final <T> List<T> take(Iterable<? extends T> source, int count) {
        List<T> list = new ArrayList<T>();
        if (count <= 0) {
            return list;
        }
        for (T item : source) {
            list.add(item);
            if (list.size() >= count) {
                break;
            }
        }
        return list;
    }

    public static final <T> List<T> toList(Iterable<? extends T> source) {
        List<T> list = new ArrayList<T>();
        for (T item : source) {
            list.add(item);
        }
        return list;
    }

    public static final <T> Set<T> toSet(Iterable<? extends T> source) {
        Set<T> set = new HashSet<T>();
        for (T item : source) {
            set.add(item);
        }
        return set;
    }
}
