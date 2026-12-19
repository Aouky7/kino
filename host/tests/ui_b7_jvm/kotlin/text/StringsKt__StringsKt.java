package kotlin.text;

/**
 * Public double for the package-private Kotlin string facade methods the shipped class calls.
 *
 * <p>Not final: the stdlib facade chain (IterablesKt/TuplesKt/...) subclasses these, so
 * shadowing them with a final class breaks class linking.
 *
 * <p>The released DEX invokes {@code trim}/{@code isBlank} on that facade directly; the stdlib jar
 * keeps it package-private, which the JVM refuses from another package, so the replay supplies an
 * accessible copy with the same CharSequence contracts.
 */
public class StringsKt__StringsKt {
    private StringsKt__StringsKt() {
    }

    public static final CharSequence trim(CharSequence text) {
        return text.toString().trim();
    }

    public static final boolean isBlank(CharSequence text) {
        return text.toString().trim().isEmpty();
    }
}
