// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.collections;
public class ArraysKt___ArraysKt {
    public static <T> boolean contains(T[] values, T value) { throw new AssertionError(); }
    public static String joinToString$default(byte[] values, CharSequence separator, CharSequence prefix,
            CharSequence postfix, int limit, CharSequence truncated,
            kotlin.jvm.functions.Function1<? super Byte, ? extends CharSequence> transform,
            int mask, Object marker) { throw new AssertionError(); }
}
