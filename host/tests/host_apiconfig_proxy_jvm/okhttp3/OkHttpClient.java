// B5f harness double: the scripted client every runnable reaches through OkHttp.client().
package okhttp3;

import java.util.ArrayList;
import java.util.List;

public class OkHttpClient {
    public static final List<String> calls = new ArrayList<String>();
    public static int code = 200;
    public static String body = "";
    public static boolean fail = false;
    public static String failMessage = "boom";

    public static void reset(int status, String text, boolean failure, String message) {
        calls.clear();
        code = status;
        body = text;
        fail = failure;
        failMessage = message;
    }

    public Call newCall(final Request request) {
        calls.add("newCall:" + request.url + "|" + request.headers);
        return new Call() {
            public Response execute() {
                calls.add("execute");
                if (fail) {
                    throw new RuntimeException(failMessage);
                }
                return new Response(code, body);
            }
        };
    }
}
