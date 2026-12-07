// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.io;
public class FilesKt__FileReadWriteKt {
    public static String readText$default(java.io.File file, java.nio.charset.Charset charset,
            int mask, Object marker) { throw new AssertionError(); }
    public static void writeText$default(java.io.File file, String text, java.nio.charset.Charset charset,
            int mask, Object marker) { throw new AssertionError(); }
}
