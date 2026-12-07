// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.jvm.internal;
public class Intrinsics {
    public static boolean areEqual(Object first, Object second) { throw new AssertionError(); }
}
