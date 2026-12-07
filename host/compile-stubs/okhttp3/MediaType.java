// Compile-only ABI fixture; never include in a runtime artifact.
package okhttp3;
public final class MediaType {
    public String subtype() { throw new AssertionError(); }
}
