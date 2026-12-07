// Compile-only ABI fixture; never include in a runtime artifact.
package java.util.zip;
public class ZipFile implements java.io.Closeable {
    public ZipFile(java.io.File file) { throw new AssertionError(); }
    public ZipFile(String path) { throw new AssertionError(); }
    public java.util.Enumeration<? extends ZipEntry> entries() { throw new AssertionError(); }
    public ZipEntry getEntry(String name) { throw new AssertionError(); }
    public java.io.InputStream getInputStream(ZipEntry entry) { throw new AssertionError(); }
    public void close() { throw new AssertionError(); }
}
