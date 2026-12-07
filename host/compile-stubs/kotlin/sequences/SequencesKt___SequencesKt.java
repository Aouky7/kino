// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.sequences;
public class SequencesKt___SequencesKt {
    public static <T, R> Sequence<R> map(Sequence<? extends T> values,
            kotlin.jvm.functions.Function1<? super T, ? extends R> transform) { throw new AssertionError(); }
    public static <T> Sequence<T> filterNot(Sequence<? extends T> values,
            kotlin.jvm.functions.Function1<? super T, Boolean> predicate) { throw new AssertionError(); }
    public static <T> java.util.List<T> toList(Sequence<? extends T> values) { throw new AssertionError(); }
}
