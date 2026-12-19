// B5f harness double: a scripted body with a close log.
package okhttp3;

import java.io.ByteArrayInputStream;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;

public class ResponseBody implements java.io.Closeable {
    public static final List<String> calls = new ArrayList<String>();
    private final String text;

    public ResponseBody(String value) {
        text = value;
    }

    public static void reset() {
        calls.clear();
    }

    public String string() {
        calls.add("string");
        return text;
    }

    public InputStream byteStream() {
        calls.add("byteStream");
        try {
            return new ByteArrayInputStream(text.getBytes("UTF-8"));
        } catch (Exception failure) {
            throw new RuntimeException(failure);
        }
    }

    public void close() {
        calls.add("close");
    }
}
