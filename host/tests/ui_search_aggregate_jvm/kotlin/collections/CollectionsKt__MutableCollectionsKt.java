package kotlin.collections;

import java.util.Collection;

/**
 * Test double of the Kotlin stdlib facade part the frozen class calls.
 *
 * <p>{@code addAll} is the mutable-collection extension: add every element, report whether any add
 * changed the collection.
 */
public class CollectionsKt__MutableCollectionsKt {

    private CollectionsKt__MutableCollectionsKt() {
    }

    public static boolean addAll(Collection target, Iterable source) {
        boolean changed = false;
        for (Object item : source) {
            if (target.add(item)) {
                changed = true;
            }
        }
        return changed;
    }
}
