package kotlin;

/**
 * Public double for the Kotlin resume check.
 *
 * <p>The replay only ever hands a plain value to a resumed continuation, never a {@code Failure},
 * so the check is a no-op; both sides call it identically.
 */
public class ResultKt {
    private ResultKt() {
    }

    public static void throwOnFailure(Object value) {
    }
}
