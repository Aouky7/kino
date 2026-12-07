// Compile-only checked-exception erasure; runtime always uses the platform class.
package java.lang;
public class InterruptedException extends RuntimeException {
    public InterruptedException() { throw new AssertionError(); }
    public InterruptedException(String message) { throw new AssertionError(); }
}
