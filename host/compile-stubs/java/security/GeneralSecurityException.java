// Compile-only checked-exception erasure; runtime always uses the platform class.
package java.security;
public class GeneralSecurityException extends RuntimeException {
    public GeneralSecurityException() { throw new AssertionError(); }
    public GeneralSecurityException(String message) { throw new AssertionError(); }
    public GeneralSecurityException(String message, Throwable cause) { throw new AssertionError(); }
    public GeneralSecurityException(Throwable cause) { throw new AssertionError(); }
}
