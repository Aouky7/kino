// Compile-only declaration; never include in a runtime artifact.
package okhttp3;

public class Request {
    public static class Builder {
        public Builder() { }

        public Builder url(String url) { throw new AssertionError("compile-only"); }

        public Builder header(String name, String value) { throw new AssertionError("compile-only"); }

        public Request build() { throw new AssertionError("compile-only"); }
    }
}
