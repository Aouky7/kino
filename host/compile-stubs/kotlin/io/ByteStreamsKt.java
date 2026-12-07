// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.io;
public class ByteStreamsKt {
    public static byte[] readBytes(java.io.InputStream input) { throw new AssertionError(); }
}
