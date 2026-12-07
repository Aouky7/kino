// Compile-only ABI fixture; never include in a runtime artifact.
package java.io;
public class FileOutputStream extends OutputStream {
    public FileOutputStream(File file) { throw new AssertionError(); }
    public void write(int value) { throw new AssertionError(); }
    public void write(byte[] buffer, int offset, int length) { throw new AssertionError(); }
    public FileDescriptor getFD() { throw new AssertionError(); }
}
