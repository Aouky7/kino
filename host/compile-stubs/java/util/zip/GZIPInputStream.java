// Compile-only ABI fixture; never include in a runtime artifact.
package java.util.zip;
public class GZIPInputStream extends InflaterInputStream {
    public GZIPInputStream(java.io.InputStream source) { super(source); }
}
