package org.json;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Minimal JVM boundary double for Android's org.json.JSONObject (B1a only builds maps). */
public class JSONObject {
    public static final Object NULL = new Object();
    final Map<String, Object> values = new LinkedHashMap<String, Object>();

    public JSONObject() { }

    public JSONObject(Map map) {
        if (map == null) return;
        List<String> keys = new ArrayList<String>();
        for (Object key : map.keySet()) keys.add(String.valueOf(key));
        Collections.sort(keys);
        for (String key : keys) values.put(key, map.get(key));
    }

    public JSONObject put(String key, Object value) {
        values.put(key, value);
        return this;
    }

    public Object get(String key) throws JSONException {
        if (!values.containsKey(key)) throw new JSONException(key);
        return values.get(key);
    }

    public boolean has(String key) { return values.containsKey(key); }

    @Override
    public String toString() {
        StringBuilder builder = new StringBuilder("{");
        boolean first = true;
        for (Map.Entry<String, Object> entry : values.entrySet()) {
            if (!first) builder.append(',');
            first = false;
            builder.append(quote(entry.getKey())).append(':').append(value(entry.getValue()));
        }
        return builder.append('}').toString();
    }

    private static String value(Object value) {
        if (value == null || value == NULL) return "null";
        if (value instanceof Number || value instanceof Boolean) return String.valueOf(value);
        if (value instanceof Map) return new JSONObject((Map) value).toString();
        if (value instanceof Collection) {
            StringBuilder builder = new StringBuilder("[");
            boolean first = true;
            for (Object item : (Collection) value) {
                if (!first) builder.append(',');
                first = false;
                builder.append(value(item));
            }
            return builder.append(']').toString();
        }
        return quote(String.valueOf(value));
    }

    private static String quote(String text) {
        StringBuilder builder = new StringBuilder("\"");
        for (int index = 0; index < text.length(); index++) {
            char c = text.charAt(index);
            if (c == '"' || c == '\\') builder.append('\\').append(c);
            else if (c == '\n') builder.append("\\n");
            else if (c == '\r') builder.append("\\r");
            else if (c == '\t') builder.append("\\t");
            else builder.append(c);
        }
        return builder.append('"').toString();
    }
}
