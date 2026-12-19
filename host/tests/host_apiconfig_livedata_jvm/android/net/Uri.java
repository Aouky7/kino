// B6b harness double: parses the query string so getQueryParameter answers like the platform.
package android.net;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class Uri {
    public static final List<String> calls = new ArrayList<String>();
    private final String url;

    private Uri(String value) {
        url = value;
    }

    public static void reset() {
        calls.clear();
    }

    public static Uri parse(String value) {
        calls.add("parse:" + value);
        return new Uri(value);
    }

    public String getQueryParameter(String key) {
        calls.add("getQueryParameter:" + key);
        int index = url.indexOf('?');
        if (index < 0) return null;
        for (String pair : url.substring(index + 1).split("&")) {
            int eq = pair.indexOf('=');
            if (eq < 0) continue;
            if (pair.substring(0, eq).equals(key)) return pair.substring(eq + 1);
        }
        return null;
    }
}
