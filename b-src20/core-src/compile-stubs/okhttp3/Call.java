// Compile-only declaration; never include in a runtime artifact.
package okhttp3;

public interface Call {
    Response execute();
}
