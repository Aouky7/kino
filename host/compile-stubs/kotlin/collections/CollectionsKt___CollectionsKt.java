// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.collections;
public class CollectionsKt___CollectionsKt {
    public static <T> kotlin.sequences.Sequence<T> asSequence(Iterable<? extends T> values) {
        throw new AssertionError();
    }
    public static <T> java.util.Set<T> toSet(Iterable<? extends T> values) { throw new AssertionError(); }
    public static <T> java.util.List<T> toList(Iterable<? extends T> values) { throw new AssertionError(); }
    public static <T> java.util.List<T> distinct(Iterable<? extends T> values) { throw new AssertionError(); }
    public static <T> T firstOrNull(java.util.List<? extends T> values) { throw new AssertionError(); }
    public static String joinToString$default(Iterable values, CharSequence separator,
            CharSequence prefix, CharSequence postfix, int limit, CharSequence truncated,
            kotlin.jvm.functions.Function1 transform, int mask, Object marker) { throw new AssertionError(); }
    public static <T> T single(java.util.List<? extends T> values) { throw new AssertionError(); }
    public static <T extends Comparable<? super T>> java.util.List<T> sorted(Iterable<? extends T> values) {
        throw new AssertionError();
    }
    public static <T> java.util.List<T> sortedWith(Iterable<? extends T> values,
            java.util.Comparator<? super T> comparator) { throw new AssertionError(); }
}
