// Compile-only ABI fixture; never include in a runtime artifact.
package java.security.cert;
public class CertificateFactory {
    public static CertificateFactory getInstance(String type) { throw new AssertionError(); }
    public Certificate generateCertificate(java.io.InputStream input) { throw new AssertionError(); }
}
