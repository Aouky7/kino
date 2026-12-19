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

    public static final <T> String joinToString$default(Iterable<? extends T> source,
            CharSequence separator, CharSequence prefix, CharSequence postfix, int limit,
            CharSequence truncated, kotlin.jvm.functions.Function1 transform, int mask,
            Object marker) {
        // Kotlin masks every defaulted parameter after the receiver: separator 0x1, prefix 0x2,
        // postfix 0x4, limit 0x8, truncated 0x10, transform 0x20.
        if ((mask & 1) != 0) {
            separator = ", ";
        }
        if ((mask & 2) != 0) {
            prefix = "";
        }
        if ((mask & 4) != 0) {
            postfix = "";
        }
        if ((mask & 8) != 0) {
            limit = -1;
        }
        if ((mask & 16) != 0) {
            truncated = "...";
        }
        if ((mask & 32) != 0) {
            transform = null;
        }
        StringBuilder text = new StringBuilder();
        text.append(prefix);
        int count = 0;
        for (T item : source) {
            if (limit >= 0 && count >= limit) {
                text.append(truncated);
                break;
            }
            if (count > 0) {
                text.append(separator);
            }
            text.append(transform == null ? String.valueOf(item)
                    : String.valueOf(transform.invoke(item)));
            count++;
        }
        text.append(postfix);
        return text.toString();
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

    public static final <T> List<T> sortedWith(Iterable<? extends T> source,
            java.util.Comparator<? super T> comparator) {
        List<T> list = new ArrayList<T>();
        for (T item : source) {
            list.add(item);
        }
        list.sort(comparator);
        return list;
    }

    public static final <T> List<T> toMutableList(Iterable<? extends T> source) {
        List<T> list = new ArrayList<T>();
        for (T item : source) {
            list.add(item);
        }
        return list;
    }

    public static final <T> T firstOrNull(Iterable<? extends T> source) {
        java.util.Iterator<? extends T> iterator = source.iterator();
        return iterator.hasNext() ? iterator.next() : null;
    }

    /** The shipped remove path selects this overload because its receiver is a List. */
    public static final <T> T firstOrNull(List<? extends T> source) {
        return source.isEmpty() ? null : source.get(0);
    }
}
