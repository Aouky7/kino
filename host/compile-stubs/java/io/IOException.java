// Compile-only checked-exception erasure; runtime always uses the platform class.
package java.io;
public class IOException extends RuntimeException {
    public IOException() { throw new AssertionError(); }
    public IOException(String message) { throw new AssertionError(); }
    public IOException(String message, Throwable cause) { throw new AssertionError(); }
    public IOException(Throwable cause) { throw new AssertionError(); }
}
