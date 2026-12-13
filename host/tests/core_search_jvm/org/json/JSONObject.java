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
    public int optInt(String key) { return optInt(key, 0); }
    public long optLong(String key) { return optLong(key, 0L); }
    public long optLong(String key, long fallback) {
        try { return getLong(key); } catch (Exception error) { return fallback; }
    }
    public double optDouble(String key) { return optDouble(key, Double.NaN); }
    public double optDouble(String key, double fallback) {
        try {
            Object value = get(key);
            return value instanceof Number ? ((Number) value).doubleValue() : Double.parseDouble(String.valueOf(value));
        } catch (Exception error) { return fallback; }
    }
    public boolean optBoolean(String key) { return optBoolean(key, false); }
    public boolean optBoolean(String key, boolean fallback) {
        Object value = opt(key);
        if (value instanceof Boolean) return ((Boolean) value).booleanValue();
        if (value == null || value == NULL) return fallback;
        return Boolean.parseBoolean(String.valueOf(value));
    }
    public boolean getBoolean(String key) throws JSONException {
        Object value = get(key);
        if (!(value instanceof Boolean)) throw new JSONException(key);
        return ((Boolean) value).booleanValue();
    }
    public boolean isNull(String key) { return !values.containsKey(key) || values.get(key) == NULL; }
    public Set<String> keySet() { return values.keySet(); }
    public Iterator<String> keys() { return values.keySet().iterator(); }
    public int length() { return values.size(); }
    public JSONObject put(String key, boolean value) { values.put(key, Boolean.valueOf(value)); return this; }
    public JSONObject put(String key, int value) { values.put(key, Integer.valueOf(value)); return this; }
    public JSONObject put(String key, long value) { values.put(key, Long.valueOf(value)); return this; }
    public JSONObject put(String key, double value) { values.put(key, Double.valueOf(value)); return this; }
    public JSONObject putOpt(String key, Object value) { if (value != null) values.put(key, value); return this; }
    public Object remove(String key) { return values.remove(key); }
    @Override public String toString() { return values.toString(); }
}
