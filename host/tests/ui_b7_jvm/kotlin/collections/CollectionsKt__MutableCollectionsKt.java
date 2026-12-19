package kotlin.collections;

import java.util.Iterator;
import java.util.List;

import kotlin.jvm.functions.Function1;

/**
 * Public desk port of the package-private Kotlin facade the shipped bytecode calls.
 *
 * <p>The DEX refers to {@code CollectionsKt__MutableCollectionsKt} directly, but that class is
 * not public in the stdlib jar, so a class in another loader cannot reach it.  The replay compiles
 * this public twin onto the harness classpath first; both sides then run the same predicate
 * removal.
 */
public final class CollectionsKt__MutableCollectionsKt {

    private CollectionsKt__MutableCollectionsKt() {
    }

    public static final <T> boolean removeAll(List<T> list, Function1<T, Boolean> predicate) {
        boolean removed = false;
        Iterator<T> iterator = list.iterator();
        while (iterator.hasNext()) {
            if (predicate.invoke(iterator.next())) {
                iterator.remove();
                removed = true;
            }
        }
        return removed;
    }

    public static final <T> boolean addAll(java.util.Collection<? super T> target,
            Iterable<? extends T> source) {
        boolean added = false;
        for (T item : source) {
            target.add(item);
            added = true;
        }
        return added;
    }
}
