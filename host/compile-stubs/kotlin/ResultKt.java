// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin;
public class ResultKt {
    public static void throwOnFailure(Object value) { throw new AssertionError(); }
    public static Object createFailure(Throwable failure) { throw new AssertionError(); }
}
