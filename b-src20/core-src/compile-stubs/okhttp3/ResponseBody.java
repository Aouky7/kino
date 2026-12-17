// Compile-only declaration; never include in a runtime artifact.
// `string()` is declared without `throws IOException` so Kotlin-authored call sites
// (which never carried a catch block) can be expressed as Java sources.
package okhttp3;

public class ResponseBody {
    public String string() { throw new AssertionError("compile-only"); }
}
