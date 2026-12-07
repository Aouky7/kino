// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin;
public final class Result {
    public static final Companion Companion = null;
    // Java spelling; the scoped build backend restores constructor-impl in DEX.
    public static Object constructor_impl(Object value) { throw new AssertionError(); }
    public static final class Companion {}
}
