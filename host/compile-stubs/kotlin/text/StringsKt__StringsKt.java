// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.text;
public class StringsKt__StringsKt {
    public static CharSequence trim(CharSequence input) { throw new AssertionError(); }
    public static boolean contains(CharSequence input, CharSequence other, boolean ignoreCase) { throw new AssertionError(); }
    public static boolean isBlank(CharSequence input) { throw new AssertionError(); }
    public static boolean startsWith$default(CharSequence input, char prefix, boolean ignoreCase,
            int mask, Object marker) { throw new AssertionError(); }
    public static java.util.List<String> split$default(CharSequence input, char[] delimiters,
            boolean ignoreCase, int limit, int mask, Object marker) { throw new AssertionError(); }
}
