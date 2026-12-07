// Compile-only ABI fixture; never include in a runtime artifact.
package okhttp3;
public class OkHttpClient implements Call.Factory {
    public Call newCall(Request request) { throw new AssertionError(); }
    public static final class Builder {
        public Builder() { throw new AssertionError(); }
        public Builder connectTimeout(long value, java.util.concurrent.TimeUnit unit) { throw new AssertionError(); }
        public Builder readTimeout(long value, java.util.concurrent.TimeUnit unit) { throw new AssertionError(); }
        public Builder followRedirects(boolean follow) { throw new AssertionError(); }
        public OkHttpClient build() { throw new AssertionError(); }
    }
}
