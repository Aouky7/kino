// Compile-only ABI fixture; never include in a runtime artifact.
package java.io;
public final class FileDescriptor {
    public void sync() { throw new AssertionError(); }
}
