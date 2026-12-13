package kotlin.collections;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.List;

/**
 * Test double of the Kotlin stdlib facade part the frozen class calls.
 *
 * <p>Semantics follow the shipped implementations: {@code toMutableList} copies into an ArrayList,
 * and {@code sortedWith} copies and then applies {@code List.sort} - including the {@code size <= 1}
 * short circuit, so a single surviving entry is never compared.
 */
public class CollectionsKt___CollectionsKt {

    private CollectionsKt___CollectionsKt() {
    }

    public static List toMutableList(Collection source) {
        return new ArrayList(source);
    }

    public static List sortedWith(Iterable source, Comparator comparator) {
        List copy = new ArrayList();
        for (Object item : source) {
            copy.add(item);
        }
        if (copy.size() > 1) {
            copy.sort(comparator);
        }
        return copy;
    }
}
