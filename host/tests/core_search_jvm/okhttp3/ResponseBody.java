package okhttp3;

import core.search.fixture.SearchBridge;
import java.io.IOException;

/** Test double for the OkHttp body; body() == null when the fixture has no body. */
public class ResponseBody {
    private final String text;

    public ResponseBody(String text) { this.text = text; }

    public String string() throws IOException {
        SearchBridge.event("body.string");
        if (SearchBridge.httpThrows) throw new IOException("fixture-body-failure");
        return text;
    }

    public void close() { }
}
