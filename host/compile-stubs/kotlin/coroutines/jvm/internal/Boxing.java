// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.coroutines.jvm.internal; public class Boxing { public static Boolean boxBoolean(boolean value) { throw new AssertionError(); } public static Long boxLong(long value) { throw new AssertionError(); } }
