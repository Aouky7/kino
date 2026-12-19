package kotlin.coroutines.intrinsics;

/**
 * Public double for the package-private Kotlin intrinsics facade the suspend state machines call.
 *
 * <p>The stdlib keeps the facade package-private, which the JVM refuses to a caller in another
 * package, so the replay supplies an accessible copy. The marker is this class's own singleton:
 * every double and every compared return value uses it.
 */
public class IntrinsicsKt__IntrinsicsKt {
    private static final Object SUSPENDED = new Object();

    private IntrinsicsKt__IntrinsicsKt() {
    }

    public static final Object getCOROUTINE_SUSPENDED() {
        return SUSPENDED;
    }
}
