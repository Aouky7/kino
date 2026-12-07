package org.json;

import java.io.StringReader;
import java.util.*;
import javax.json.*;

/** JVM boundary adapter, not Android's org.json implementation. */
public class JSONObject {
    public static final Object NULL = new Object();
    final Map<String, Object> values = new LinkedHashMap<>();
    public JSONObject() {}
    public JSONObject(String text) throws JSONException {
        try (JsonReader reader = Json.createReader(new StringReader(text))) {
            JsonObject object = reader.readObject();
            for (String key : object.keySet()) values.put(key, convert(object.get(key)));
        } catch (Exception error) { throw new JSONException(error.toString()); }
    }
    static Object convert(JsonValue value) {
        switch (value.getValueType()) {
            case OBJECT:
                JSONObject object = new JSONObject();
                for (Map.Entry<String, JsonValue> entry : ((JsonObject) value).entrySet())
                    object.values.put(entry.getKey(), convert(entry.getValue()));
                return object;
            case ARRAY:
                JSONArray array = new JSONArray();
                for (JsonValue entry : (JsonArray) value) array.values.add(convert(entry));
                return array;
            case STRING: return ((JsonString) value).getString();
            case NUMBER:
                JsonNumber number = (JsonNumber) value;
                if (!number.isIntegral()) return Double.valueOf(number.doubleValue());
                long integer = number.longValue();
                if (integer >= Integer.MIN_VALUE && integer <= Integer.MAX_VALUE) return Integer.valueOf((int) integer);
                return Long.valueOf(integer);
            case TRUE: return Boolean.TRUE;
            case FALSE: return Boolean.FALSE;
            default: return NULL;
        }
    }
    public JSONObject put(String key, Object value) { values.put(key, value); return this; }
    public Object opt(String key) { return values.get(key); }
    public boolean has(String key) { return values.containsKey(key); }
    public Object get(String key) throws JSONException {
        if (!values.containsKey(key)) throw new JSONException(key);
        return values.get(key);
    }
    public String getString(String key) throws JSONException {
        Object value = get(key);
        if (value == NULL) throw new JSONException(key);
        return String.valueOf(value);
    }
    public String optString(String key) { return optString(key, ""); }
    public String optString(String key, String fallback) {
        Object value = opt(key);
        return value == null || value == NULL ? fallback : String.valueOf(value);
    }
    public JSONObject getJSONObject(String key) throws JSONException {
        Object value = get(key);
        if (!(value instanceof JSONObject)) throw new JSONException(key);
        return (JSONObject) value;
    }
    public JSONObject optJSONObject(String key) {
        Object value = opt(key);
        return value instanceof JSONObject ? (JSONObject) value : null;
    }
    public JSONArray getJSONArray(String key) throws JSONException {
        Object value = get(key);
        if (!(value instanceof JSONArray)) throw new JSONException(key);
        return (JSONArray) value;
    }
    public JSONArray optJSONArray(String key) {
        Object value = opt(key);
        return value instanceof JSONArray ? (JSONArray) value : null;
    }
    public int getInt(String key) throws JSONException {
        Object value = get(key);
        try { return value instanceof Number ? ((Number) value).intValue() : (int) Double.parseDouble((String) value); }
        catch (Exception error) { throw new JSONException(key); }
    }
    public long getLong(String key) throws JSONException {
        Object value = get(key);
        try { return value instanceof Number ? ((Number) value).longValue() : (long) Double.parseDouble((String) value); }
        catch (Exception error) { throw new JSONException(key); }
    }
    public int optInt(String key, int fallback) {
        try { return getInt(key); } catch (Exception error) { return fallback; }
    }
    public Object remove(String key) { return values.remove(key); }
}
