package kotlin.collections;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/**
 * Public double for the package-private Kotlin facade the shipped class calls.
 *
 * <p>Not final: the stdlib facade chain (IterablesKt/TuplesKt/...) subclasses these, so
 * shadowing them with a final class breaks class linking.
 *
 * <p>The released DEX invokes {@code CollectionsKt__CollectionsKt.emptyList()} directly; the
 * stdlib jar keeps that facade package-private, which the JVM refuses from another package, so
 * the replay supplies an accessible copy that returns the same immutable empty list.
 */
public class CollectionsKt__CollectionsKt {
    private CollectionsKt__CollectionsKt() {
    }

    public static final <T> List<T> listOf(T[] values) {
        List<T> list = new ArrayList<T>(Arrays.asList(values));
        return java.util.Collections.unmodifiableList(list);
    }

    public static final <T> List<T> emptyList() {
        return Collections.emptyList();
    }
}
