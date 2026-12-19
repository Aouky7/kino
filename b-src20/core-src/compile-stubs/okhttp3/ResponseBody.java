// Compile-only declaration; never include in a runtime artifact.
// `string()` is declared without `throws IOException` so Kotlin-authored call sites
// (which never carried a catch block) can be expressed as Java sources.
package okhttp3;

public class ResponseBody implements java.io.Closeable {
    public String string() { throw new AssertionError("compile-only"); }

    public java.io.InputStream byteStream() { throw new AssertionError("compile-only"); }

    public void close() { throw new AssertionError("compile-only"); }
}
