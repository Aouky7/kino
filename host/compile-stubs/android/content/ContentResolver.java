// Compile-only ABI fixture; never include in a runtime artifact.
package android.content;
public abstract class ContentResolver {
    public java.io.InputStream openInputStream(android.net.Uri uri) { throw new AssertionError(); }
}
