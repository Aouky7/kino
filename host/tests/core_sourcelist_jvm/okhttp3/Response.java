package okhttp3;

import core.sourcelist.fixture.ListBridge;

public class Response {
    private final String body;

    public Response(String body) { this.body = body; }

    public boolean isSuccessful() { return ListBridge.httpCode >= 200 && ListBridge.httpCode < 300; }

    public int code() { return ListBridge.httpCode; }

    public ResponseBody body() {
        if (body == null) return null;
        return new ResponseBody(body);
    }

    /**
     * resolvePushDetail releases the response in a try-with-resources block; the double keeps
     * no resources, so closing is a no-op that still proves the release path ran.
     */
    public void close() {
        ListBridge.event("response.close");
    }
}
