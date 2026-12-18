package org.json;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Minimal JVM boundary double for Android's org.json.JSONObject (B1a-B3 seams). */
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

    /** Parses an object literal; the exercised B3 bodies decode player results this way. */
    public JSONObject(String text) throws JSONException {
        Object parsed = Json.parse(text);
        if (!(parsed instanceof Map)) throw new JSONException("not an object");
        for (Map.Entry<?, ?> entry : ((Map<?, ?>) parsed).entrySet()) {
            values.put(String.valueOf(entry.getKey()), entry.getValue());
        }
    }

    public JSONObject put(String key, Object value) {
        values.put(key, value == null ? NULL : value);
        return this;
    }

    /** Android overloads: the seam stores boxed primitives, exactly as the platform does. */
    public JSONObject put(String key, int value) {
        return put(key, (Object) Integer.valueOf(value));
    }

    public JSONObject put(String key, long value) {
        return put(key, (Object) Long.valueOf(value));
    }

    public JSONObject put(String key, double value) {
        return put(key, (Object) Double.valueOf(value));
    }

    public JSONObject put(String key, boolean value) {
        return put(key, (Object) Boolean.valueOf(value));
    }

    public Object get(String key) throws JSONException {
        if (!values.containsKey(key)) throw new JSONException(key);
        return values.get(key);
    }

    public boolean has(String key) { return values.containsKey(key); }

    public String optString(String key) { return optString(key, ""); }

    public String optString(String key, String fallback) {
        Object value = values.get(key);
        if (value == null || value == NULL) return fallback;
        return String.valueOf(value);
    }

    public int optInt(String key, int fallback) {
        Object value = values.get(key);
        if (value instanceof Number) return ((Number) value).intValue();
        if (value instanceof String) {
            try { return Integer.parseInt((String) value); } catch (NumberFormatException ignored) { }
        }
        return fallback;
    }

    public JSONObject optJSONObject(String key) {
        Object value = values.get(key);
        return value instanceof JSONObject ? (JSONObject) value : null;
    }

    public JSONArray optJSONArray(String key) {
        Object value = values.get(key);
        return value instanceof JSONArray ? (JSONArray) value : null;
    }

    public Iterator<String> keys() { return values.keySet().iterator(); }

    @Override
    public String toString() {
        StringBuilder builder = new StringBuilder("{");
        boolean first = true;
        for (Map.Entry<String, Object> entry : values.entrySet()) {
            if (!first) builder.append(',');
            first = false;
            builder.append(quote(entry.getKey())).append(':').append(render(entry.getValue()));
        }
        return builder.append('}').toString();
    }

    static String render(Object value) {
        if (value == null || value == NULL) return "null";
        if (value instanceof Number || value instanceof Boolean) return String.valueOf(value);
        if (value instanceof JSONObject || value instanceof JSONArray) return value.toString();
        if (value instanceof Map) return new JSONObject((Map) value).toString();
        if (value instanceof Collection) {
            StringBuilder builder = new StringBuilder("[");
            boolean first = true;
            for (Object item : (Collection) value) {
                if (!first) builder.append(',');
                first = false;
                builder.append(render(item));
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
