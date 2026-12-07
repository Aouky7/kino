// Compile-only ABI fixture; never include in a runtime artifact.
package okhttp3;
public abstract class ResponseBody implements java.io.Closeable {
    public abstract MediaType contentType();
    public abstract long contentLength();
    public java.io.InputStream byteStream() { throw new AssertionError(); }
    public void close() { throw new AssertionError(); }
}
