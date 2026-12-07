// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.ranges;
public final class IntRange implements Iterable<Integer> {
    public java.util.Iterator<Integer> iterator() { throw new AssertionError(); }
}
