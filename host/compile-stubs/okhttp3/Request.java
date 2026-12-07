// Compile-only ABI fixture; never include in a runtime artifact.
package okhttp3;
public final class Request {
    public static final class Builder {
        public Builder() { throw new AssertionError(); }
        public Builder url(HttpUrl url) { throw new AssertionError(); }
        public Request build() { throw new AssertionError(); }
    }
}
