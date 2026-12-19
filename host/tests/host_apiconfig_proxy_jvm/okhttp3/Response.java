// B5f harness double: the scripted HTTP response.
package okhttp3;

import java.util.ArrayList;
import java.util.List;

public class Response implements java.io.Closeable {
    public static final List<String> calls = new ArrayList<String>();
    private final int status;
    private final String body;

    public Response(int code, String text) {
        status = code;
        body = text;
    }

    public static void reset() {
        calls.clear();
    }

    public int code() {
        calls.add("code");
        return status;
    }

    public boolean isSuccessful() {
        calls.add("isSuccessful");
        return status >= 200 && status < 300;
    }

    public ResponseBody body() {
        calls.add("body");
        return body == null ? null : new ResponseBody(body);
    }

    public void close() {
        calls.add("close");
    }
}
