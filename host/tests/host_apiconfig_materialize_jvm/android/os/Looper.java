// B5a harness double: Android Looper is not available on the JVM.
package android.os;

public class Looper {
    private static final Looper MAIN = new Looper();
    public static Looper getMainLooper() { return MAIN; }
}
