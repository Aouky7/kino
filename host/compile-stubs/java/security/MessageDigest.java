// Compile-only ABI fixture; never include in a runtime artifact.
package java.security;
public abstract class MessageDigest {
    public static MessageDigest getInstance(String algorithm) { throw new AssertionError(); }
    public byte[] digest() { throw new AssertionError(); }
    public byte[] digest(byte[] bytes) { throw new AssertionError(); }
    public void update(byte[] bytes, int offset, int length) { throw new AssertionError(); }
}
