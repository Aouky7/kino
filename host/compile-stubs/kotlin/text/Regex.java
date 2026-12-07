// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.text;
public final class Regex {
    public Regex(String pattern) { throw new AssertionError(); }
    public boolean matches(CharSequence input) { throw new AssertionError(); }
}
