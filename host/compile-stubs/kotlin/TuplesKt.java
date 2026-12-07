// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin;
public final class TuplesKt {
    public static <A, B> Pair<A, B> to(A first, B second) { throw new AssertionError(); }
}
