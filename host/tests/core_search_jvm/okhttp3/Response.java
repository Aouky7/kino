package okhttp3;

import core.search.fixture.SearchBridge;

public class Response {
    private final String body;

    public Response(String body) { this.body = body; }

    public boolean isSuccessful() { return SearchBridge.httpCode >= 200 && SearchBridge.httpCode < 300; }

    public int code() { return SearchBridge.httpCode; }

    public ResponseBody body() {
        if (body == null) return null;
        return new ResponseBody(body);
    }
}
