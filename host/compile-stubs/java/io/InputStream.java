// Compile-only ABI fixture; never include in a runtime artifact.
package java.io;
public abstract class InputStream implements Closeable {
    public abstract int read() throws IOException;
    public int read(byte[] buffer) { throw new AssertionError(); }
    public int read(byte[] buffer, int offset, int length) { throw new AssertionError(); }
    public void close() { throw new AssertionError(); }
}
