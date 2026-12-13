package android.os;

/** Test double: pins the SDK_INT the frozen class initialiser reads. */
public final class Build {
    private Build() {
    }

    public static final class VERSION {
        public static int SDK_INT = 34;

        private VERSION() {
        }
    }
}
