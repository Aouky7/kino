// Compile-only ABI fixture; never include in a runtime artifact.
package java.security;
public abstract class Signature {
    public static Signature getInstance(String algorithm) { throw new AssertionError(); }
    public void initVerify(java.security.cert.Certificate certificate) { throw new AssertionError(); }
    public void update(byte[] bytes) { throw new AssertionError(); }
    public boolean verify(byte[] signature) { throw new AssertionError(); }
}
