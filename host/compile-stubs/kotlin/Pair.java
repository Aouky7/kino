// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin;
public final class Pair<A, B> {
    public Pair(A first, B second) { throw new AssertionError(); }
    public A component1() { throw new AssertionError(); }
    public B component2() { throw new AssertionError(); }
}
