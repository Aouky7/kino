// B5f harness double: records the request url and headers the runnables build.
package okhttp3;

import java.util.ArrayList;
import java.util.List;

public class Request {
    public final String url;
    public final List<String> headers;

    Request(String url, List<String> headers) {
        this.url = url;
        this.headers = headers;
    }

    public static class Builder {
        private String url = "";
        private final List<String> headers = new ArrayList<String>();

        public Builder() { }

        public Builder url(String value) {
            url = value;
            return this;
        }

        public Builder header(String name, String value) {
            headers.add(name + ":" + value);
            return this;
        }

        public Request build() {
            return new Request(url, headers);
        }
    }
}
